#!/usr/bin/env python3
"""
Global Education Analytics
UNESCO UIS - PostgreSQL Data Loader

Datasets:
    SDG
    OPRI

Database:
    global_education_analytics

Features:
    - PostgreSQL COPY
    - CSV schema validation
    - Atomic transactions
    - Chunk-based loading
    - Row-count validation
    - Logging
    - Loading summary
    - Safe reload protection
"""

from __future__ import annotations

import argparse
import csv
import io
import logging
import os
import sys
import time

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import psycopg2

from psycopg2 import sql
from psycopg2.extensions import connection as PGConnection

from dotenv import load_dotenv


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

LOG_DIR = PROJECT_ROOT / "logs"

REPORT_DIR = PROCESSED_DIR / "reports"

LOG_FILE = LOG_DIR / "load.log"

REPORT_FILE = REPORT_DIR / "loading_summary.txt"

CHUNK_SIZE = 100_000

DATASETS = ("SDG", "OPRI")

TABLES = (
    "country",
    "data_national",
    "data_regional",
    "label",
    "metadata",
    "region",
)

EXPECTED_ROWS = {
    "SDG": {
        "country": 241,
        "data_national": 1_678_896,
        "data_regional": 604_301,
        "label": 3_212,
        "metadata": 1_736_796,
        "region": 7_183,
    },
    "OPRI": {
        "country": 241,
        "data_national": 5_042_054,
        "data_regional": 2_412_241,
        "label": 2_029,
        "metadata": 2_948_371,
        "region": 7_183,
    },
}

EXPECTED_COLUMNS = {
    "country": (
        "COUNTRY_ID",
        "COUNTRY_NAME_EN",
        "SOURCE_DATASET",
        "HAS_COUNTRY",
    ),
    "data_national": (
        "INDICATOR_ID",
        "COUNTRY_ID",
        "YEAR",
        "VALUE",
        "MAGNITUDE",
        "QUALIFIER",
        "SOURCE_DATASET",
        "COUNTRY_NAME_EN",
        "INDICATOR_LABEL_EN",
        "INVALID_YEAR",
        "HAS_VALUE",
        "HAS_INDICATOR",
        "HAS_COUNTRY",
    ),
    "data_regional": (
        "INDICATOR_ID",
        "REGION_ID",
        "YEAR",
        "VALUE",
        "MAGNITUDE",
        "QUALIFIER",
        "SOURCE_DATASET",
        "INDICATOR_LABEL_EN",
        "INVALID_YEAR",
        "HAS_VALUE",
        "HAS_INDICATOR",
        "HAS_REGION",
    ),
    "label": (
        "INDICATOR_ID",
        "INDICATOR_LABEL_EN",
        "SOURCE_DATASET",
        "HAS_INDICATOR",
    ),
    "metadata": (
        "INDICATOR_ID",
        "COUNTRY_ID",
        "YEAR",
        "TYPE",
        "METADATA",
        "SOURCE_DATASET",
        "COUNTRY_NAME_EN",
        "INDICATOR_LABEL_EN",
        "INVALID_YEAR",
        "HAS_INDICATOR",
        "HAS_COUNTRY",
    ),
    "region": (
        "REGION_ID",
        "COUNTRY_ID",
        "COUNTRY_NAME_EN",
        "SOURCE_DATASET",
        "HAS_COUNTRY",
        "HAS_REGION",
    ),
}


# ============================================================
# 2. LOGGING
# ============================================================

def configure_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(message)s"
        ),
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(
                LOG_FILE,
                encoding="utf-8",
            ),
        ],
        force=True,
    )


logger = logging.getLogger(__name__)


# ============================================================
# 3. DATABASE CONFIGURATION
# ============================================================

def get_connection() -> PGConnection:
    """
    Create PostgreSQL connection using environment variables.
    """

    load_dotenv(PROJECT_ROOT / ".env")

    database = (
        os.getenv("DB_NAME")
        or os.getenv("POSTGRES_DB")
        or "global_education_analytics"
    )

    user = (
        os.getenv("DB_USER")
        or os.getenv("POSTGRES_USER")
        or os.getenv("USER")
    )

    password = (
        os.getenv("DB_PASSWORD")
        or os.getenv("POSTGRES_PASSWORD")
    )

    host = (
        os.getenv("DB_HOST")
        or os.getenv("POSTGRES_HOST")
        or "/tmp"
    )

    port = int(
        os.getenv("DB_PORT")
        or os.getenv("POSTGRES_PORT")
        or "5432"
    )

    connection_parameters = {
        "dbname": database,
        "user": user,
        "host": host,
        "port": port,
        "connect_timeout": 15,
        "application_name": "global_education_loader",
    }

    if password:
        connection_parameters["password"] = password

    connection_parameters = {
        key: value
        for key, value in connection_parameters.items()
        if value is not None
    }

    connection = psycopg2.connect(
        **connection_parameters
    )

    connection.autocommit = False

    logger.info(
        "Connected to PostgreSQL database: %s",
        database,
    )

    return connection


# ============================================================
# 4. DATA STRUCTURES
# ============================================================

@dataclass
class LoadResult:
    dataset: str
    table: str
    source_rows: int
    loaded_rows: int
    chunks: int
    duration: float
    status: str


# ============================================================
# 5. FILE PATHS
# ============================================================

def get_csv_path(
    dataset: str,
    table: str,
) -> Path:

    return (
        PROCESSED_DIR
        / dataset
        / "clean"
        / f"{dataset.lower()}_{table}_clean.csv"
    )


# ============================================================
# 6. CSV VALIDATION
# ============================================================

def validate_csv(
    path: Path,
    table: str,
) -> None:

    if not path.is_file():
        raise FileNotFoundError(
            f"CSV file not found: {path}"
        )

    if path.stat().st_size == 0:
        raise ValueError(
            f"CSV file is empty: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.reader(file)

        try:
            columns = next(reader)
        except StopIteration:
            raise ValueError(
                f"CSV has no header: {path}"
            )

    expected = EXPECTED_COLUMNS[table]

    if tuple(columns) != expected:
        raise ValueError(
            f"Column mismatch in {path}\n"
            f"Expected: {expected}\n"
            f"Found: {tuple(columns)}"
        )

    logger.info(
        "CSV schema validated: %s",
        path.name,
    )


# ============================================================
# 7. DATABASE TABLE VALIDATION
# ============================================================

def validate_database_table(
    connection: PGConnection,
    schema_name: str,
    table_name: str,
) -> None:

    query = """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
    """

    with connection.cursor() as cursor:

        cursor.execute(
            query,
            (schema_name, table_name),
        )

        columns = [
            row[0]
            for row in cursor.fetchall()
        ]

    expected = [
        column.lower()
        for column in EXPECTED_COLUMNS[table_name]
    ]

    if columns != expected:
        raise ValueError(
            f"Database column mismatch: "
            f"{schema_name}.{table_name}\n"
            f"Expected: {expected}\n"
            f"Found: {columns}"
        )


# ============================================================
# 8. ROW COUNT
# ============================================================

def count_table_rows(
    connection: PGConnection,
    schema_name: str,
    table_name: str,
) -> int:

    query = sql.SQL(
        "SELECT COUNT(*) FROM {}.{}"
    ).format(
        sql.Identifier(schema_name),
        sql.Identifier(table_name),
    )

    with connection.cursor() as cursor:
        cursor.execute(query)
        return int(cursor.fetchone()[0])


# ============================================================
# 9. CSV CHUNK GENERATOR
# ============================================================

def csv_chunks(
    path: Path,
    chunk_size: int,
):
    """
    Generate PostgreSQL-compatible CSV chunks.

    Preserves quoted multiline fields and converts
    missing values to an explicit NULL marker.
    """

    null_marker = "__UNESCO_NULL__"

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as source:

        reader = csv.reader(source)

        next(reader)

        while True:

            rows = []

            for _ in range(chunk_size):

                try:
                    row = next(reader)
                except StopIteration:
                    break

                normalized = [
                    null_marker if value == "" else value
                    for value in row
                ]

                rows.append(normalized)

            if not rows:
                break

            buffer = io.StringIO(newline="")

            writer = csv.writer(
                buffer,
                delimiter=",",
                quotechar='"',
                quoting=csv.QUOTE_ALL,
                doublequote=True,
                lineterminator="\n",
            )

            writer.writerows(rows)

            buffer.seek(0)

            yield buffer, len(rows)
# ============================================================
# 10. POSTGRESQL COPY
# ============================================================

def copy_chunk(
    connection: PGConnection,
    schema_name: str,
    table_name: str,
    buffer: io.StringIO,
) -> None:

    columns = [
        column.lower()
        for column in EXPECTED_COLUMNS[table_name]
    ]

    query = sql.SQL(
        """
        COPY {}.{} ({})
        FROM STDIN
        WITH (
            FORMAT CSV,
            DELIMITER ',',
            QUOTE '"',
            ESCAPE '"',
            NULL '__UNESCO_NULL__',
            FORCE_NULL ({})
        )
        """
    ).format(
        sql.Identifier(schema_name),
        sql.Identifier(table_name),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),
    )

    with connection.cursor() as cursor:

        cursor.copy_expert(
            query.as_string(connection),
            buffer,
        )


# ============================================================
# 11. LOAD ONE TABLE
# ============================================================

def load_table(
    connection: PGConnection,
    dataset: str,
    table_name: str,
    chunk_size: int,
    replace: bool,
) -> LoadResult:

    schema_name = dataset.lower()

    path = get_csv_path(
        dataset,
        table_name,
    )

    start = time.perf_counter()

    logger.info(
        "Loading %s.%s",
        schema_name,
        table_name,
    )

    validate_csv(
        path,
        table_name,
    )

    validate_database_table(
        connection,
        schema_name,
        table_name,
    )

    existing_rows = count_table_rows(
        connection,
        schema_name,
        table_name,
    )

    if existing_rows > 0 and not replace:

        raise RuntimeError(
            f"Table {schema_name}.{table_name} "
            f"already contains {existing_rows:,} rows. "
            f"Use --replace to reload."
        )

    loaded_rows = 0
    chunks = 0

    try:

        if replace:

            truncate_query = sql.SQL(
                "TRUNCATE TABLE {}.{}"
            ).format(
                sql.Identifier(schema_name),
                sql.Identifier(table_name),
            )

            with connection.cursor() as cursor:
                cursor.execute(truncate_query)

        for buffer, row_count in csv_chunks(
            path,
            chunk_size,
        ):

            copy_chunk(
                connection,
                schema_name,
                table_name,
                buffer,
            )

            loaded_rows += row_count
            chunks += 1

            logger.info(
                "%s.%s | chunk=%s | "
                "rows=%s | total=%s",
                schema_name,
                table_name,
                chunks,
                row_count,
                loaded_rows,
            )

            buffer.close()

        expected_rows = EXPECTED_ROWS[
            dataset
        ][table_name]

        if loaded_rows != expected_rows:

            raise ValueError(
                f"Source row mismatch for "
                f"{schema_name}.{table_name}: "
                f"expected={expected_rows:,}, "
                f"loaded={loaded_rows:,}"
            )

        database_rows = count_table_rows(
            connection,
            schema_name,
            table_name,
        )

        if database_rows != loaded_rows:

            raise ValueError(
                f"Database row mismatch for "
                f"{schema_name}.{table_name}: "
                f"CSV={loaded_rows:,}, "
                f"PostgreSQL={database_rows:,}"
            )

        connection.commit()

    except Exception:

        connection.rollback()

        logger.exception(
            "Loading failed: %s.%s",
            schema_name,
            table_name,
        )

        raise

    duration = (
        time.perf_counter() - start
    )

    logger.info(
        "SUCCESS | %s.%s | "
        "rows=%s | chunks=%s | "
        "duration=%.2fs",
        schema_name,
        table_name,
        loaded_rows,
        chunks,
        duration,
    )

    return LoadResult(
        dataset=dataset,
        table=table_name,
        source_rows=expected_rows,
        loaded_rows=loaded_rows,
        chunks=chunks,
        duration=duration,
        status="SUCCESS",
    )


# ============================================================
# 12. SUMMARY REPORT
# ============================================================

def write_report(
    results: list[LoadResult],
    duration: float,
) -> None:

    total_rows = sum(
        result.loaded_rows
        for result in results
    )

    total_chunks = sum(
        result.chunks
        for result in results
    )

    lines = [
        "=" * 75,
        "GLOBAL EDUCATION ANALYTICS",
        "UNESCO UIS - POSTGRESQL LOADING SUMMARY",
        "=" * 75,
        f"Generated: {datetime.now().isoformat()}",
        "Database: global_education_analytics",
        f"Tables loaded: {len(results)}",
        f"Total loaded rows: {total_rows:,}",
        f"Total chunks: {total_chunks:,}",
        f"Duration: {duration:.2f} seconds",
        "",
        "TABLE RESULTS",
        "-" * 75,
    ]

    for result in results:

        lines.append(
            f"{result.dataset:<5} | "
            f"{result.table:<15} | "
            f"rows={result.loaded_rows:>10,} | "
            f"chunks={result.chunks:>3} | "
            f"status={result.status}"
        )

    lines.extend([
        "=" * 75,
        "POSTGRESQL LOADING COMPLETED SUCCESSFULLY",
        "=" * 75,
    ])

    REPORT_FILE.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    logger.info(
        "Loading report saved: %s",
        REPORT_FILE,
    )


# ============================================================
# 13. COMMAND LINE ARGUMENTS
# ============================================================

def parse_arguments():

    parser = argparse.ArgumentParser(
        description=(
            "Load UNESCO UIS cleaned CSV files "
            "into PostgreSQL."
        )
    )

    parser.add_argument(
        "--dataset",
        choices=("SDG", "OPRI", "ALL"),
        default="ALL",
    )

    parser.add_argument(
        "--table",
        choices=TABLES,
        default=None,
    )

    parser.add_argument(
        "--chunk-size",
        type=int,
        default=CHUNK_SIZE,
    )

    parser.add_argument(
        "--replace",
        action="store_true",
        help=(
            "Replace existing table contents "
            "using TRUNCATE."
        ),
    )

    return parser.parse_args()


# ============================================================
# 14. MAIN PIPELINE
# ============================================================

def main() -> int:

    configure_logging()

    args = parse_arguments()

    if args.chunk_size <= 0:
        logger.error(
            "Chunk size must be positive."
        )
        return 1

    datasets = (
        DATASETS
        if args.dataset == "ALL"
        else (args.dataset,)
    )

    tables = (
        TABLES
        if args.table is None
        else (args.table,)
    )

    logger.info("=" * 75)
    logger.info(
        "GLOBAL EDUCATION ANALYTICS - DATA LOADING"
    )
    logger.info("=" * 75)

    start = time.perf_counter()

    results = []

    connection = None

    try:

        connection = get_connection()

        for dataset in datasets:

            for table_name in tables:

                result = load_table(
                    connection=connection,
                    dataset=dataset,
                    table_name=table_name,
                    chunk_size=args.chunk_size,
                    replace=args.replace,
                )

                results.append(result)

        duration = (
            time.perf_counter() - start
        )

        write_report(
            results,
            duration,
        )

        logger.info("=" * 75)
        logger.info(
            "POSTGRESQL LOADING COMPLETED SUCCESSFULLY"
        )
        logger.info("=" * 75)

        return 0

    except Exception:

        logger.exception(
            "PostgreSQL loading pipeline failed."
        )

        return 1

    finally:

        if connection is not None:
            connection.close()

            logger.info(
                "PostgreSQL connection closed."
            )


if __name__ == "__main__":
    sys.exit(main())