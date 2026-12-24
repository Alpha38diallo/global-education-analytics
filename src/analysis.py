"""
============================================================
GLOBAL EDUCATION ANALYTICS
UNESCO UIS - PYTHON SQL ANALYSIS PIPELINE
============================================================

Module:
    src/analysis.py

Description:
    Execute validated SQL analyses against PostgreSQL
    and export results to CSV files.

Project:
    Global Education Analytics

Source:
    UNESCO Institute for Statistics (UIS)

Release:
    November 2026

Datasets:
    1. SDG
    2. OPRI

Database:
    global_education_analytics

PostgreSQL schemas:
    sdg
    opri

Features:
    - PostgreSQL connection
    - SQL file validation
    - Automatic SQL query extraction
    - Read-only SQL execution
    - Individual CSV exports
    - Result validation
    - Missing value analysis
    - Execution statistics
    - Analysis summary report
    - Logging
    - Error handling
    - Command-line arguments

Important:
    - Raw datasets are never modified.
    - Cleaned datasets are never modified.
    - PostgreSQL tables are never modified.
    - All SQL analyses must be SELECT queries.
    - Missing values are never invented.
    - Existing analysis CSV files are replaced on rerun.
    - Each SQL analysis is exported separately.

============================================================
"""

import argparse
import csv
import logging
import re
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SRC_DIR = PROJECT_ROOT / "src"

SQL_DIR = PROJECT_ROOT / "sql"

SQL_FILE = SQL_DIR / "queries.sql"

DATA_DIR = PROJECT_ROOT / "data"

PROCESSED_DIR = DATA_DIR / "processed"

ANALYSIS_DIR = PROCESSED_DIR / "analysis"

REPORTS_DIR = PROCESSED_DIR / "reports"

LOGS_DIR = PROJECT_ROOT / "logs"

LOG_FILE = LOGS_DIR / "analysis.log"

ANALYSIS_REPORT_FILE = (
    REPORTS_DIR / "analysis_report.csv"
)

ANALYSIS_SUMMARY_FILE = (
    REPORTS_DIR / "analysis_summary.txt"
)


# ============================================================
# 2. ENVIRONMENT CONFIGURATION
# ============================================================

load_dotenv(PROJECT_ROOT / ".env")


def get_environment_variable(names, default=None):
    """
    Return the first non-empty environment variable.

    Supports multiple naming conventions.
    """

    import os

    for name in names:

        value = os.getenv(name)

        if value is not None and value.strip():

            return value.strip()

    return default


DB_HOST = get_environment_variable(
    ["POSTGRES_HOST", "DB_HOST", "PGHOST"],
    "localhost",
)

DB_PORT = int(
    get_environment_variable(
        ["POSTGRES_PORT", "DB_PORT", "PGPORT"],
        "5432",
    )
)

DB_NAME = get_environment_variable(
    ["POSTGRES_DB", "DB_NAME", "PGDATABASE"],
    "global_education_analytics",
)

DB_USER = get_environment_variable(
    ["POSTGRES_USER", "DB_USER", "PGUSER"],
    None,
)

DB_PASSWORD = get_environment_variable(
    ["POSTGRES_PASSWORD", "DB_PASSWORD", "PGPASSWORD"],
    None,
)


# ============================================================
# 3. ANALYSIS CONFIGURATION
# ============================================================

EXPECTED_ANALYSES = 15

ANALYSIS_PERIOD_START = 2000

ANALYSIS_PERIOD_END = 2026

EXPECTED_DATABASE = "global_education_analytics"

EXPECTED_SCHEMAS = [
    "sdg",
    "opri",
]

CSV_ENCODING = "utf-8-sig"

CSV_SEPARATOR = ","

CSV_FLOAT_FORMAT = "%.10g"

SQL_TIMEOUT_SECONDS = 600


# ============================================================
# 4. ANALYSIS NAMES
# ============================================================

ANALYSIS_NAMES = {

    1: "dataset_observation_counts",

    2: "temporal_coverage",

    3: "country_coverage",

    4: "primary_completion_rate",

    5: "youth_literacy_rate",

    6: "female_youth_literacy_rate",

    7: "public_education_expenditure",

    8: "primary_enrollment_rate",

    9: "gender_parity_index",

    10: "annual_indicator_evolution",

    11: "country_comparison",

    12: "sdg_opri_comparison",

    13: "missing_value_analysis",

    14: "extreme_value_detection",

    15: "country_education_ranking",

}


# ============================================================
# 5. CREATE OUTPUT DIRECTORIES
# ============================================================

def create_directories():
    """
    Create required output directories.
    """

    directories = [
        ANALYSIS_DIR,
        REPORTS_DIR,
        LOGS_DIR,
    ]

    for directory in directories:

        directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# ============================================================
# 6. LOGGING CONFIGURATION
# ============================================================

def configure_logging():
    """
    Configure console and file logging.
    """

    create_directories()

    logger = logging.getLogger(
        "global_education_analysis"
    )

    logger.setLevel(logging.INFO)

    logger.handlers.clear()

    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    console_handler = logging.StreamHandler(
        sys.stdout
    )

    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    logger.addHandler(file_handler)

    return logger


LOGGER = configure_logging()


# ============================================================
# 7. VALIDATE SQL FILE
# ============================================================

def validate_sql_file():
    """
    Validate the SQL analysis file.
    """

    LOGGER.info(
        "Validating SQL analysis file"
    )

    if not SQL_FILE.exists():

        raise FileNotFoundError(
            f"SQL file not found: {SQL_FILE}"
        )

    if not SQL_FILE.is_file():

        raise ValueError(
            f"Invalid SQL file path: {SQL_FILE}"
        )

    if SQL_FILE.stat().st_size == 0:

        raise ValueError(
            "SQL analysis file is empty"
        )

    content = SQL_FILE.read_text(
        encoding="utf-8-sig"
    )

    if not content.strip():

        raise ValueError(
            "SQL analysis file contains no SQL"
        )

    LOGGER.info(
        "SQL file validated: %s",
        SQL_FILE,
    )

    return content


# ============================================================
# 8. REMOVE SQL COMMENTS
# ============================================================

def remove_sql_comments(sql_query):
    """
    Remove line comments and block comments.

    This function is designed for the validated
    queries.sql structure used in this project.
    """

    sql_query = re.sub(
        r"/\*.*?\*/",
        "",
        sql_query,
        flags=re.DOTALL,
    )

    sql_query = re.sub(
        r"(?m)^\s*--.*$",
        "",
        sql_query,
    )

    return sql_query.strip()


# ============================================================
# 9. VALIDATE READ-ONLY QUERY
# ============================================================

def validate_read_only_query(sql_query):
    """
    Validate that a query uses the expected
    read-only SQL structure.

    This is a structural safety check.
    Database permissions and read-only
    transactions provide additional protection.
    """

    cleaned_query = remove_sql_comments(
        sql_query
    )

    if not cleaned_query:

        raise ValueError(
            "Empty SQL query detected"
        )

    normalized_query = cleaned_query.strip()

    if not re.match(
        r"^(SELECT|WITH)\b",
        normalized_query,
        flags=re.IGNORECASE,
    ):

        raise ValueError(
            "Only SELECT or WITH queries are allowed"
        )

    forbidden_patterns = [
        r"\bINSERT\b",
        r"\bUPDATE\b",
        r"\bDELETE\b",
        r"\bDROP\b",
        r"\bALTER\b",
        r"\bTRUNCATE\b",
        r"\bCREATE\b",
        r"\bMERGE\b",
        r"\bCALL\b",
        r"\bDO\b",
        r"\bCOPY\b",
        r"\bGRANT\b",
        r"\bREVOKE\b",
        r"\bVACUUM\b",
        r"\bREFRESH\b",
        r"\bINTO\b",
        r"\bFOR\s+UPDATE\b",
        r"\bFOR\s+SHARE\b",
    ]

    for pattern in forbidden_patterns:

        if re.search(
            pattern,
            normalized_query,
            flags=re.IGNORECASE,
        ):

            raise ValueError(
                "Potentially modifying SQL detected: "
                f"{pattern}"
            )

    return cleaned_query


# ============================================================
# 10. EXTRACT SQL ANALYSES
# ============================================================

def extract_sql_analyses(sql_content):
    """
    Extract the 15 numbered SQL analyses.

    Expected SQL headings:

        -- QUERY 01
        -- QUERY 02
        ...
        -- QUERY 15

    The script uses these markers to identify
    each analysis independently.
    """

    LOGGER.info(
        "Extracting SQL analyses"
    )

    marker_pattern = re.compile(
        r"(?m)^\s*--\s*QUERY\s+(\d{1,2})\s*$",
        flags=re.IGNORECASE,
    )

    matches = list(
        marker_pattern.finditer(sql_content)
    )

    if len(matches) != EXPECTED_ANALYSES:

        raise ValueError(
            "Expected "
            f"{EXPECTED_ANALYSES} SQL analyses, "
            f"found {len(matches)}"
        )

    analyses = {}

    for index, match in enumerate(matches):

        analysis_number = int(
            match.group(1)
        )

        start_position = match.end()

        if index + 1 < len(matches):

            end_position = (
                matches[index + 1].start()
            )

        else:

            end_position = len(sql_content)

        section = sql_content[
            start_position:end_position
        ]

        cleaned_section = remove_sql_comments(
            section
        )

        statements = [
            statement.strip()
            for statement in cleaned_section.split(";")
            if statement.strip()
        ]

        if len(statements) != 1:

            raise ValueError(
                f"Analysis {analysis_number:02d} "
                "must contain exactly one SQL statement"
            )

        sql_query = validate_read_only_query(
            statements[0]
        )

        if analysis_number in analyses:

            raise ValueError(
                "Duplicate SQL analysis number: "
                f"{analysis_number}"
            )

        if analysis_number not in ANALYSIS_NAMES:

            raise ValueError(
                "Unknown SQL analysis number: "
                f"{analysis_number}"
            )

        analyses[analysis_number] = {

            "number": analysis_number,

            "name": ANALYSIS_NAMES[
                analysis_number
            ],

            "sql": sql_query,

        }

    expected_numbers = set(
        range(1, EXPECTED_ANALYSES + 1)
    )

    actual_numbers = set(
        analyses.keys()
    )

    if actual_numbers != expected_numbers:

        missing = sorted(
            expected_numbers - actual_numbers
        )

        raise ValueError(
            f"Missing SQL analyses: {missing}"
        )

    LOGGER.info(
        "%s SQL analyses extracted successfully",
        len(analyses),
    )

    return dict(
        sorted(analyses.items())
    )


# ============================================================
# 11. CREATE POSTGRESQL ENGINE
# ============================================================

def create_database_engine():
    """
    Create PostgreSQL connection engine.
    """

    LOGGER.info(
        "Creating PostgreSQL connection engine"
    )

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
    )

    engine = create_engine(
        connection_url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=0,
        connect_args={
            "connect_timeout": 15,
            "options": (
                f"-c statement_timeout="
                f"{SQL_TIMEOUT_SECONDS * 1000}"
            ),
        },
    )

    return engine


# ============================================================
# 12. VALIDATE DATABASE CONNECTION
# ============================================================

def validate_database_connection(engine):
    """
    Validate PostgreSQL database and schemas.
    """

    LOGGER.info(
        "Validating PostgreSQL connection"
    )

    with engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        database_user = connection.execute(
            text("SELECT current_user")
        ).scalar_one()

        if database_name != EXPECTED_DATABASE:

            raise ValueError(
                "Unexpected PostgreSQL database: "
                f"{database_name}"
            )

        schema_query = text(
            """
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN ('sdg', 'opri')
            """
        )

        schemas = {
            row[0]
            for row in connection.execute(
                schema_query
            )
        }

        missing_schemas = (
            set(EXPECTED_SCHEMAS) - schemas
        )

        if missing_schemas:

            raise ValueError(
                "Missing PostgreSQL schemas: "
                f"{sorted(missing_schemas)}"
            )

        LOGGER.info(
            "Connected successfully | "
            "database=%s | user=%s",
            database_name,
            database_user,
        )

        LOGGER.info(
            "PostgreSQL schemas validated: %s",
            ", ".join(sorted(schemas)),
        )


# ============================================================
# 13. EXECUTE ONE SQL ANALYSIS
# ============================================================

def execute_analysis(
    engine,
    analysis_number,
    analysis,
):
    """
    Execute one SQL analysis and export results.

    Each query runs inside a read-only transaction.
    """

    analysis_name = analysis["name"]

    sql_query = analysis["sql"]

    LOGGER.info(
        "-" * 70
    )

    LOGGER.info(
        "Executing analysis %02d: %s",
        analysis_number,
        analysis_name,
    )

    start_time = time.perf_counter()

    with engine.connect() as connection:

        connection.exec_driver_sql(
            "SET TRANSACTION READ ONLY"
        )

        dataframe = pd.read_sql_query(
            text(sql_query),
            connection,
        )

    execution_time = (
        time.perf_counter() - start_time
    )

    if dataframe.columns.duplicated().any():

        raise ValueError(
            "Duplicate output column names in "
            f"analysis {analysis_number:02d}"
        )

    output_filename = (
        f"{analysis_number:02d}_"
        f"{analysis_name}.csv"
    )

    output_path = (
        ANALYSIS_DIR / output_filename
    )

    dataframe.to_csv(
        output_path,
        index=False,
        encoding=CSV_ENCODING,
        sep=CSV_SEPARATOR,
        float_format=CSV_FLOAT_FORMAT,
        na_rep="",
        quoting=csv.QUOTE_MINIMAL,
    )

    total_rows = len(dataframe)

    total_columns = len(dataframe.columns)

    missing_values = int(
        dataframe.isna().sum().sum()
    )

    duplicate_rows = int(
        dataframe.duplicated().sum()
    )

    file_size_kb = (
        output_path.stat().st_size / 1024
    )

    LOGGER.info(
        "Analysis %02d completed | "
        "rows=%s | columns=%s | %.2fs",
        analysis_number,
        total_rows,
        total_columns,
        execution_time,
    )

    LOGGER.info(
        "Missing values: %s | "
        "Duplicate result rows: %s",
        missing_values,
        duplicate_rows,
    )

    LOGGER.info(
        "Saved: %s",
        output_path,
    )

    return {

        "analysis_number": analysis_number,

        "analysis_name": analysis_name,

        "status": "SUCCESS",

        "rows": total_rows,

        "columns": total_columns,

        "missing_values": missing_values,

        "duplicate_rows": duplicate_rows,

        "execution_seconds": round(
            execution_time,
            4,
        ),

        "file_size_kb": round(
            file_size_kb,
            2,
        ),

        "output_file": output_filename,

        "executed_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

    }


# ============================================================
# 14. VALIDATE EXPORTED CSV
# ============================================================

def validate_exported_csv(
    output_filename,
    expected_rows,
    expected_columns,
):
    """
    Validate CSV export dimensions.

    Uses streaming CSV reading to avoid loading
    large result files into memory.
    """

    output_path = (
        ANALYSIS_DIR / output_filename
    )

    if not output_path.exists():

        raise FileNotFoundError(
            f"Missing exported CSV: {output_path}"
        )

    with output_path.open(
        "r",
        encoding=CSV_ENCODING,
        newline="",
    ) as file:

        reader = csv.reader(file)

        header = next(reader, None)

        if header is None:

            raise ValueError(
                f"Empty CSV export: {output_filename}"
            )

        actual_columns = len(header)

        actual_rows = 0

        for row in reader:

            if len(row) != actual_columns:

                raise ValueError(
                    "Malformed CSV record in "
                    f"{output_filename}"
                )

            actual_rows += 1

    if actual_rows != expected_rows:

        raise ValueError(
            f"CSV row mismatch: {output_filename} | "
            f"expected={expected_rows} | "
            f"actual={actual_rows}"
        )

    if actual_columns != expected_columns:

        raise ValueError(
            f"CSV column mismatch: {output_filename} | "
            f"expected={expected_columns} | "
            f"actual={actual_columns}"
        )

    LOGGER.info(
        "CSV validated: %s | rows=%s | columns=%s",
        output_filename,
        actual_rows,
        actual_columns,
    )


# ============================================================
# 15. GENERATE ANALYSIS REPORT
# ============================================================

def generate_analysis_report(results):
    """
    Export execution statistics to CSV.
    """

    LOGGER.info(
        "Generating analysis report"
    )

    report_dataframe = pd.DataFrame(
        results
    )

    report_dataframe = report_dataframe.sort_values(
        "analysis_number"
    )

    report_dataframe.to_csv(
        ANALYSIS_REPORT_FILE,
        index=False,
        encoding=CSV_ENCODING,
    )

    LOGGER.info(
        "Analysis report saved: %s",
        ANALYSIS_REPORT_FILE,
    )

    return report_dataframe


# ============================================================
# 16. GENERATE SUMMARY REPORT
# ============================================================

def generate_summary_report(
    report_dataframe,
    total_duration,
    requested_analyses,
):
    """
    Generate human-readable analysis summary.
    """

    LOGGER.info(
        "Generating analysis summary"
    )

    successful_analyses = int(
        (
            report_dataframe["status"] == "SUCCESS"
        ).sum()
    )

    total_result_rows = int(
        report_dataframe["rows"].sum()
    )

    total_missing_values = int(
        report_dataframe["missing_values"].sum()
    )

    total_duplicate_rows = int(
        report_dataframe["duplicate_rows"].sum()
    )

    total_output_size_kb = float(
        report_dataframe["file_size_kb"].sum()
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    summary_lines = [

        "=" * 75,

        "GLOBAL EDUCATION ANALYTICS",

        "UNESCO UIS - SQL ANALYSIS SUMMARY",

        "=" * 75,

        "",

        "PROJECT",

        "-" * 75,

        f"Database: {DB_NAME}",

        "Source: UNESCO Institute for Statistics",

        "Release: November 2026",

        "Datasets: SDG, OPRI",

        (
            "Main analysis period: "
            f"{ANALYSIS_PERIOD_START}-"
            f"{ANALYSIS_PERIOD_END}"
        ),

        f"Execution date: {timestamp}",

        "",

        "EXECUTION RESULTS",

        "-" * 75,

        (
            "Requested analyses: "
            f"{requested_analyses}"
        ),

        (
            "Successful analyses: "
            f"{successful_analyses}"
        ),

        (
            "Total exported result rows: "
            f"{total_result_rows:,}"
        ),

        (
            "Total missing result cells: "
            f"{total_missing_values:,}"
        ),

        (
            "Total duplicate result rows: "
            f"{total_duplicate_rows:,}"
        ),

        (
            "Total output size: "
            f"{total_output_size_kb:.2f} KB"
        ),

        (
            "Total execution duration: "
            f"{total_duration:.2f} seconds"
        ),

        "",

        "ANALYSIS DETAILS",

        "-" * 75,

    ]

    for _, row in report_dataframe.iterrows():

        summary_lines.append(

            f"{int(row['analysis_number']):02d} | "
            f"{row['analysis_name']} | "
            f"rows={int(row['rows'])} | "
            f"columns={int(row['columns'])} | "
            f"status={row['status']}"

        )

    summary_lines.extend([

        "",

        "OUTPUT DIRECTORIES",

        "-" * 75,

        f"Analysis CSV files: {ANALYSIS_DIR}",

        f"Analysis report: {ANALYSIS_REPORT_FILE}",

        f"Analysis summary: {ANALYSIS_SUMMARY_FILE}",

        f"Log file: {LOG_FILE}",

        "",

        "DATA QUALITY NOTES",

        "-" * 75,

        (
            "Missing values are preserved "
            "in exported CSV files."
        ),

        (
            "Duplicate result rows are reported "
            "but not automatically removed."
        ),

        (
            "The sum of exported result rows is not "
            "the number of original UNESCO observations."
        ),

        (
            "SQL execution success does not establish "
            "the statistical validity of every result."
        ),

        (
            "Historical coverage may differ "
            "between indicators and countries."
        ),

        (
            "All analyses use read-only "
            "PostgreSQL transactions."
        ),

        "",

        "=" * 75,

        "ANALYSIS PIPELINE COMPLETED SUCCESSFULLY",

        "=" * 75,

    ])

    ANALYSIS_SUMMARY_FILE.write_text(
        "\n".join(summary_lines) + "\n",
        encoding="utf-8",
    )

    LOGGER.info(
        "Analysis summary saved: %s",
        ANALYSIS_SUMMARY_FILE,
    )


# ============================================================
# 17. COMMAND-LINE ARGUMENTS
# ============================================================

def parse_arguments():
    """
    Parse command-line arguments.
    """

    parser = argparse.ArgumentParser(

        description=(
            "Global Education Analytics - "
            "UNESCO UIS SQL Analysis Pipeline"
        )

    )

    parser.add_argument(

        "--analysis",

        type=int,

        choices=range(
            1,
            EXPECTED_ANALYSES + 1,
        ),

        metavar="N",

        help=(
            "Execute one analysis "
            "(number from 1 to 15)"
        ),

    )

    parser.add_argument(

        "--list",

        action="store_true",

        help="List available SQL analyses",

    )

    return parser.parse_args()


# ============================================================
# 18. LIST AVAILABLE ANALYSES
# ============================================================

def list_available_analyses():
    """
    Display all configured analyses.
    """

    print("=" * 75)

    print(
        "GLOBAL EDUCATION ANALYTICS"
    )

    print(
        "AVAILABLE SQL ANALYSES"
    )

    print("=" * 75)

    for number, name in ANALYSIS_NAMES.items():

        print(
            f"{number:02d}. {name}"
        )

    print("=" * 75)


# ============================================================
# 19. MAIN ANALYSIS PIPELINE
# ============================================================

def main():
    """
    Main SQL analysis execution pipeline.
    """

    args = parse_arguments()

    if args.list:

        list_available_analyses()

        return 0

    pipeline_start = time.perf_counter()

    engine = None

    LOGGER.info(
        "=" * 75
    )

    LOGGER.info(
        "GLOBAL EDUCATION ANALYTICS"
    )

    LOGGER.info(
        "UNESCO UIS - SQL ANALYSIS PIPELINE"
    )

    LOGGER.info(
        "=" * 75
    )

    try:

        # ----------------------------------------------------
        # STEP 1 - VALIDATE SQL FILE
        # ----------------------------------------------------

        sql_content = validate_sql_file()

        # ----------------------------------------------------
        # STEP 2 - EXTRACT SQL ANALYSES
        # ----------------------------------------------------

        analyses = extract_sql_analyses(
            sql_content
        )

        # ----------------------------------------------------
        # STEP 3 - SELECT ANALYSES
        # ----------------------------------------------------

        if args.analysis is not None:

            selected_analyses = {

                args.analysis: analyses[
                    args.analysis
                ]

            }

        else:

            selected_analyses = analyses

        LOGGER.info(
            "Selected analyses: %s",
            len(selected_analyses),
        )

        # ----------------------------------------------------
        # STEP 4 - CREATE DATABASE ENGINE
        # ----------------------------------------------------

        engine = create_database_engine()

        # ----------------------------------------------------
        # STEP 5 - VALIDATE CONNECTION
        # ----------------------------------------------------

        validate_database_connection(
            engine
        )

        # ----------------------------------------------------
        # STEP 6 - EXECUTE ANALYSES
        # ----------------------------------------------------

        results = []

        for analysis_number, analysis in (
            selected_analyses.items()
        ):

            result = execute_analysis(
                engine,
                analysis_number,
                analysis,
            )

            validate_exported_csv(
                result["output_file"],
                result["rows"],
                result["columns"],
            )

            results.append(result)

        # ----------------------------------------------------
        # STEP 7 - GENERATE REPORT
        # ----------------------------------------------------

        report_dataframe = generate_analysis_report(
            results
        )

        # ----------------------------------------------------
        # STEP 8 - GENERATE SUMMARY
        # ----------------------------------------------------

        total_duration = (
            time.perf_counter()
            - pipeline_start
        )

        generate_summary_report(
            report_dataframe,
            total_duration,
            len(selected_analyses),
        )

        # ----------------------------------------------------
        # STEP 9 - FINAL VALIDATION
        # ----------------------------------------------------

        if len(results) != len(selected_analyses):

            raise ValueError(
                "Not all selected analyses completed"
            )

        LOGGER.info(
            "=" * 75
        )

        LOGGER.info(
            "SQL ANALYSIS PIPELINE COMPLETED SUCCESSFULLY"
        )

        LOGGER.info(
            "Successful analyses: %s/%s",
            len(results),
            len(selected_analyses),
        )

        LOGGER.info(
            "Total duration: %.2f seconds",
            total_duration,
        )

        LOGGER.info(
            "CSV output directory: %s",
            ANALYSIS_DIR,
        )

        LOGGER.info(
            "=" * 75
        )

        return 0

    except (
        FileNotFoundError,
        ValueError,
        SQLAlchemyError,
        OSError,
    ):

        LOGGER.exception(
            "SQL analysis pipeline failed"
        )

        return 1

    except Exception:

        LOGGER.exception(
            "Unexpected analysis pipeline failure"
        )

        return 1

    finally:

        if engine is not None:

            engine.dispose()

            LOGGER.info(
                "PostgreSQL connection engine disposed"
            )


# ============================================================
# 20. SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    sys.exit(main())


# ============================================================
# END OF FILE
# ============================================================