"""
============================================================
GLOBAL EDUCATION ANALYTICS
UNESCO UIS - DATA TRANSFORMATION PIPELINE
============================================================

Module:
    src/transform.py

Description:
    Transform and enrich extracted UNESCO UIS datasets.

Datasets:
    - SDG
    - OPRI

Features:
    - Chunk-based processing
    - Source separation
    - Schema validation
    - Identifier normalization
    - Year validation
    - Numeric value conversion
    - Country name enrichment
    - Indicator label enrichment
    - Regional data preparation
    - Metadata preservation
    - Missing value profiling
    - Duplicate key profiling
    - Data quality reports
    - Atomic CSV exports
    - Logging

Important:
    - Raw datasets are never modified.
    - Extracted datasets are never modified.
    - Missing observations are preserved.
    - Duplicate observations are not automatically deleted.
    - VALUE is not multiplied by MAGNITUDE.
    - QUALIFIER is preserved.
    - SDG and OPRI remain separate.
    - No PostgreSQL connection is established.
    - Large datasets are processed in chunks.

============================================================
"""

import sys
import time
import logging
import csv

from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd

try:
    from src import config
except ModuleNotFoundError:
    import config


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = config.PROJECT_ROOT

PROCESSED_DIR = config.PROCESSED_DATA_DIR

REPORTS_DIR = config.REPORTS_DIR

LOGS_DIR = config.LOGS_DIR

REPORTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

LOGS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# 2. LOGGING
# ============================================================

LOG_FILE = LOGS_DIR / "transformation.log"

logger = logging.getLogger(
    "global_education_transform"
)

logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(
        sys.stdout
    )

    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


# ============================================================
# 3. PROCESSING CONFIGURATION
# ============================================================

CHUNK_SIZE = config.CSV_CHUNK_SIZE

CSV_ENCODING = config.CSV_ENCODING

OUTPUT_ENCODING = config.CSV_OUTPUT_ENCODING

DATASETS = config.DATASET_NAMES

EXPECTED_ROWS = config.EXPECTED_ROW_COUNTS

FILE_TYPES = [
    "country",
    "data_national",
    "data_regional",
    "label",
    "metadata",
    "region",
]

KEY_COLUMNS = {
    "country": ["COUNTRY_ID"],
    "data_national": [
        "INDICATOR_ID",
        "COUNTRY_ID",
        "YEAR",
    ],
    "data_regional": [
        "INDICATOR_ID",
        "REGION_ID",
        "YEAR",
    ],
    "label": ["INDICATOR_ID"],
    "metadata": [
        "INDICATOR_ID",
        "COUNTRY_ID",
        "YEAR",
        "TYPE",
    ],
    "region": [
        "REGION_ID",
        "COUNTRY_ID",
    ],
}

NUMERIC_COLUMNS = {
    "data_national": ["YEAR", "VALUE"],
    "data_regional": ["YEAR", "VALUE"],
    "metadata": ["YEAR"],
}

# Reference boundaries for basic quality checks.
# Values outside these boundaries are flagged, not removed.
MIN_VALID_YEAR = 1800
MAX_VALID_YEAR = 2100


# ============================================================
# 4. FILE PATH HELPERS
# ============================================================

def get_extracted_path(dataset, file_type):

    return (
        PROCESSED_DIR
        / dataset
        / "extracted"
        / f"{dataset.lower()}_{file_type}_extracted.csv"
    )


def get_clean_path(dataset, file_type):

    output_dir = (
        PROCESSED_DIR
        / dataset
        / "clean"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    return (
        output_dir
        / f"{dataset.lower()}_{file_type}_clean.csv"
    )


# ============================================================
# 5. INPUT VALIDATION
# ============================================================

def validate_inputs():

    logger.info(
        "Validating extracted UNESCO UIS datasets"
    )

    for dataset in DATASETS:

        for file_type in FILE_TYPES:

            path = get_extracted_path(
                dataset,
                file_type,
            )

            if not path.exists():

                raise FileNotFoundError(
                    f"Missing extracted file: {path}"
                )

            if path.stat().st_size == 0:

                raise ValueError(
                    f"Empty extracted file: {path}"
                )

            header = pd.read_csv(
                path,
                nrows=0,
                encoding=CSV_ENCODING,
            )

            expected_columns = [
                column.upper()
                for column in config.EXPECTED_COLUMNS[file_type]
            ] + ["SOURCE_DATASET"]

            if list(header.columns) != expected_columns:

                raise ValueError(
                    f"Invalid schema in {path.name}\n"
                    f"Expected: {expected_columns}\n"
                    f"Actual: {list(header.columns)}"
                )

    logger.info(
        "All 12 extracted CSV files validated"
    )


# ============================================================
# 6. NORMALIZE IDENTIFIERS
# ============================================================

def normalize_identifier(series):

    result = series.astype("string")

    result = result.str.strip()

    result = result.replace(
        {
            "": pd.NA,
            "nan": pd.NA,
            "None": pd.NA,
            "NULL": pd.NA,
        }
    )

    return result


def normalize_identifiers(df):

    result = df.copy()

    identifier_columns = [
        "INDICATOR_ID",
        "COUNTRY_ID",
        "REGION_ID",
    ]

    for column in identifier_columns:

        if column in result.columns:

            result[column] = normalize_identifier(
                result[column]
            )

    return result


# ============================================================
# 7. NORMALIZE TEXT COLUMNS
# ============================================================

def normalize_text_columns(df):

    result = df.copy()

    text_columns = [
        "COUNTRY_NAME_EN",
        "INDICATOR_LABEL_EN",
        "TYPE",
        "QUALIFIER",
        "MAGNITUDE",
    ]

    for column in text_columns:

        if column in result.columns:

            result[column] = (
                result[column]
                .astype("string")
                .str.strip()
            )

    return result


# ============================================================
# 8. NUMERIC CONVERSION
# ============================================================

def convert_numeric_columns(df, file_type):

    result = df.copy()

    for column in NUMERIC_COLUMNS.get(
        file_type,
        [],
    ):

        if column not in result.columns:
            continue

        result[column] = pd.to_numeric(
            result[column],
            errors="coerce",
        )

    if "YEAR" in result.columns:

        result["YEAR"] = (
            result["YEAR"]
            .astype("Int64")
        )

    return result


# ============================================================
# 9. DATA QUALITY FLAGS
# ============================================================

def add_quality_flags(df, file_type):

    result = df.copy()

    if "YEAR" in result.columns:

        result["INVALID_YEAR"] = (
            result["YEAR"].notna()
            & ~result["YEAR"].between(
                MIN_VALID_YEAR,
                MAX_VALID_YEAR,
            )
        ).astype("int8")

    if "VALUE" in result.columns:

        result["HAS_VALUE"] = (
            result["VALUE"].notna()
        ).astype("int8")

    if "INDICATOR_ID" in result.columns:

        result["HAS_INDICATOR"] = (
            result["INDICATOR_ID"].notna()
        ).astype("int8")

    if "COUNTRY_ID" in result.columns:

        result["HAS_COUNTRY"] = (
            result["COUNTRY_ID"].notna()
        ).astype("int8")

    if "REGION_ID" in result.columns:

        result["HAS_REGION"] = (
            result["REGION_ID"].notna()
        ).astype("int8")

    return result


# ============================================================
# 10. LOAD SMALL REFERENCE DATASETS
# ============================================================

def load_reference(dataset, file_type):

    path = get_extracted_path(
        dataset,
        file_type,
    )

    df = pd.read_csv(
        path,
        encoding=CSV_ENCODING,
        low_memory=False,
        dtype="string",
    )

    df = normalize_identifiers(df)

    df = normalize_text_columns(df)

    logger.info(
        "Loaded reference %s/%s | rows=%s",
        dataset,
        file_type,
        len(df),
    )

    return df


# ============================================================
# 11. BUILD REFERENCE LOOKUPS
# ============================================================

def build_reference_lookups(dataset):

    logger.info(
        "Building reference lookups for %s",
        dataset,
    )

    countries = load_reference(
        dataset,
        "country",
    )

    labels = load_reference(
        dataset,
        "label",
    )

    country_lookup = (
        countries
        .dropna(subset=["COUNTRY_ID"])
        .drop_duplicates(
            subset=["COUNTRY_ID"],
            keep="first",
        )
        .set_index("COUNTRY_ID")[
            "COUNTRY_NAME_EN"
        ]
        .to_dict()
    )

    indicator_lookup = (
        labels
        .dropna(subset=["INDICATOR_ID"])
        .drop_duplicates(
            subset=["INDICATOR_ID"],
            keep="first",
        )
        .set_index("INDICATOR_ID")[
            "INDICATOR_LABEL_EN"
        ]
        .to_dict()
    )

    logger.info(
        "%s lookups ready | countries=%s | indicators=%s",
        dataset,
        len(country_lookup),
        len(indicator_lookup),
    )

    return {
        "countries": country_lookup,
        "indicators": indicator_lookup,
    }


# ============================================================
# 12. ENRICH NATIONAL DATA
# ============================================================

def enrich_national_data(df, lookups):

    result = df.copy()

    result["COUNTRY_NAME_EN"] = (
        result["COUNTRY_ID"]
        .map(lookups["countries"])
    )

    result["INDICATOR_LABEL_EN"] = (
        result["INDICATOR_ID"]
        .map(lookups["indicators"])
    )

    return result


# ============================================================
# 13. ENRICH REGIONAL DATA
# ============================================================

def enrich_regional_data(df, lookups):

    result = df.copy()

    result["INDICATOR_LABEL_EN"] = (
        result["INDICATOR_ID"]
        .map(lookups["indicators"])
    )

    return result


# ============================================================
# 14. ENRICH METADATA
# ============================================================

def enrich_metadata(df, lookups):

    result = df.copy()

    result["COUNTRY_NAME_EN"] = (
        result["COUNTRY_ID"]
        .map(lookups["countries"])
    )

    result["INDICATOR_LABEL_EN"] = (
        result["INDICATOR_ID"]
        .map(lookups["indicators"])
    )

    return result


# ============================================================
# 15. TRANSFORM CHUNK
# ============================================================

def transform_chunk(
    df,
    dataset,
    file_type,
    lookups,
):

    result = normalize_identifiers(df)

    result = normalize_text_columns(result)

    result = convert_numeric_columns(
        result,
        file_type,
    )

    # Validate source provenance.
    if not (
        result["SOURCE_DATASET"] == dataset
    ).all():

        raise ValueError(
            f"Invalid source dataset in {dataset}/{file_type}"
        )

    if file_type == "data_national":

        result = enrich_national_data(
            result,
            lookups,
        )

    elif file_type == "data_regional":

        result = enrich_regional_data(
            result,
            lookups,
        )

    elif file_type == "metadata":

        result = enrich_metadata(
            result,
            lookups,
        )

    result = add_quality_flags(
        result,
        file_type,
    )

    return result


# ============================================================
# 16. QUALITY PROFILE
# ============================================================

def update_quality_profile(
    df,
    profile,
):

    for column in df.columns:

        missing_count = int(
            df[column].isna().sum()
        )

        profile["missing"][column] = (
            profile["missing"].get(
                column,
                0,
            )
            + missing_count
        )

    for flag in [
        "INVALID_YEAR",
        "HAS_VALUE",
        "HAS_INDICATOR",
        "HAS_COUNTRY",
        "HAS_REGION",
    ]:

        if flag in df.columns:

            profile["flags"][flag] = (
                profile["flags"].get(
                    flag,
                    0,
                )
                + int(df[flag].sum())
            )

    return profile


# ============================================================
# 17. DUPLICATE KEY PROFILING
# ============================================================

def count_chunk_duplicate_keys(df, file_type):

    keys = KEY_COLUMNS.get(
        file_type,
        [],
    )

    if not keys:
        return 0

    if not all(
        key in df.columns
        for key in keys
    ):
        return 0

    return int(
        df.duplicated(
            subset=keys,
            keep="first",
        ).sum()
    )


# ============================================================
# 18. TRANSFORM SINGLE FILE
# ============================================================

def transform_file(
    dataset,
    file_type,
    lookups,
):

    input_path = get_extracted_path(
        dataset,
        file_type,
    )

    output_path = get_clean_path(
        dataset,
        file_type,
    )

    temporary_path = output_path.with_suffix(
        ".csv.tmp"
    )

    logger.info("-" * 75)

    logger.info(
        "Transforming %s/%s",
        dataset,
        file_type,
    )

    start_time = time.perf_counter()

    total_rows = 0

    total_chunks = 0

    duplicate_keys = 0

    profile = {
        "missing": {},
        "flags": {},
    }

    first_chunk = True

    if temporary_path.exists():
        temporary_path.unlink()

    try:

        reader = pd.read_csv(
            input_path,
            chunksize=CHUNK_SIZE,
            encoding=CSV_ENCODING,
            low_memory=False,
            dtype={
                "INDICATOR_ID": "string",
                "COUNTRY_ID": "string",
                "REGION_ID": "string",
            },
        )

        for chunk in reader:

            total_chunks += 1

            cleaned = transform_chunk(
                chunk,
                dataset,
                file_type,
                lookups,
            )

            duplicate_keys += count_chunk_duplicate_keys(
                cleaned,
                file_type,
            )

            profile = update_quality_profile(
                cleaned,
                profile,
            )

            cleaned.to_csv(
                temporary_path,
                mode="w" if first_chunk else "a",
                header=first_chunk,
                index=False,
                encoding=OUTPUT_ENCODING,
                sep=",",
                quoting=csv.QUOTE_ALL,
                quotechar='"',
                doublequote=True,
                lineterminator="\n",
            )


            first_chunk = False

            total_rows += len(cleaned)

            logger.info(
                "%s/%s | chunk=%s | rows=%s | total=%s",
                dataset,
                file_type,
                total_chunks,
                len(cleaned),
                total_rows,
            )

        expected_rows = EXPECTED_ROWS[
            dataset
        ][file_type]

        if total_rows != expected_rows:

            raise ValueError(
                f"{dataset}/{file_type}: "
                f"expected {expected_rows:,} rows, "
                f"found {total_rows:,}"
            )

        temporary_path.replace(
            output_path
        )

    except Exception:

        if temporary_path.exists():
            temporary_path.unlink()

        raise

    duration = (
        time.perf_counter()
        - start_time
    )

    logger.info(
        "%s/%s transformed | rows=%s | chunks=%s | %.2fs",
        dataset,
        file_type,
        total_rows,
        total_chunks,
        duration,
    )

    result = {
        "dataset": dataset,
        "file_type": file_type,
        "input_file": str(
            input_path.relative_to(PROJECT_ROOT)
        ),
        "output_file": str(
            output_path.relative_to(PROJECT_ROOT)
        ),
        "expected_rows": expected_rows,
        "transformed_rows": total_rows,
        "chunks": total_chunks,
        "duplicate_keys_within_chunks": duplicate_keys,
        "missing_values_total": sum(
            profile["missing"].values()
        ),
        "invalid_year_rows": profile["flags"].get(
            "INVALID_YEAR",
            0,
        ),
        "duration_seconds": round(
            duration,
            2,
        ),
        "status": "SUCCESS",
        "transformed_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    return result, profile


# ============================================================
# 19. GENERATE TRANSFORMATION REPORT
# ============================================================

def generate_transformation_report(results):

    report_path = (
        REPORTS_DIR
        / "transformation_report.csv"
    )

    pd.DataFrame(results).to_csv(
        report_path,
        index=False,
        encoding="utf-8",
    )

    logger.info(
        "Transformation report saved: %s",
        report_path,
    )

    return report_path


# ============================================================
# 20. GENERATE QUALITY REPORT
# ============================================================

def generate_quality_report(
    quality_results,
):

    rows = []

    for item in quality_results:

        dataset = item["dataset"]
        file_type = item["file_type"]
        profile = item["profile"]

        for column, count in profile["missing"].items():

            rows.append(
                {
                    "dataset": dataset,
                    "file_type": file_type,
                    "metric": "missing_values",
                    "column": column,
                    "value": count,
                }
            )

        for flag, count in profile["flags"].items():

            rows.append(
                {
                    "dataset": dataset,
                    "file_type": file_type,
                    "metric": "quality_flag_sum",
                    "column": flag,
                    "value": count,
                }
            )

    report_path = (
        REPORTS_DIR
        / "transformation_quality_report.csv"
    )

    pd.DataFrame(rows).to_csv(
        report_path,
        index=False,
        encoding="utf-8",
    )

    logger.info(
        "Quality report saved: %s",
        report_path,
    )

    return report_path


# ============================================================
# 21. GENERATE SUMMARY
# ============================================================

def generate_summary(
    results,
    duration,
):

    summary_path = (
        REPORTS_DIR
        / "transformation_summary.txt"
    )

    total_rows = sum(
        result["transformed_rows"]
        for result in results
    )

    total_chunks = sum(
        result["chunks"]
        for result in results
    )

    lines = [
        "=" * 75,
        "GLOBAL EDUCATION ANALYTICS",
        "UNESCO UIS - TRANSFORMATION SUMMARY",
        "=" * 75,
        "",
        f"Datasets: {', '.join(DATASETS)}",
        f"Files transformed: {len(results)}",
        f"Total transformed rows: {total_rows:,}",
        f"Total chunks processed: {total_chunks:,}",
        f"Chunk size: {CHUNK_SIZE:,}",
        f"Duration: {duration:.2f} seconds",
        "",
        "FILE RESULTS",
        "-" * 75,
    ]

    for result in results:

        lines.append(
            f"{result['dataset']:5} | "
            f"{result['file_type']:15} | "
            f"rows={result['transformed_rows']:>10,} | "
            f"chunks={result['chunks']:>4} | "
            f"duplicates={result['duplicate_keys_within_chunks']:>8,} | "
            f"status={result['status']}"
        )

    lines.extend(
        [
            "",
            "=" * 75,
            "TRANSFORMATION COMPLETED SUCCESSFULLY",
            "=" * 75,
        ]
    )

    summary_path.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    logger.info(
        "Transformation summary saved: %s",
        summary_path,
    )

    return summary_path


# ============================================================
# 22. MAIN PIPELINE
# ============================================================

def main():

    pipeline_start = time.perf_counter()

    logger.info("=" * 75)
    logger.info("GLOBAL EDUCATION ANALYTICS")
    logger.info("UNESCO UIS - DATA TRANSFORMATION PIPELINE")
    logger.info("=" * 75)

    try:

        validate_inputs()

        results = []

        quality_results = []

        for dataset in DATASETS:

            lookups = build_reference_lookups(
                dataset
            )

            for file_type in FILE_TYPES:

                result, profile = transform_file(
                    dataset,
                    file_type,
                    lookups,
                )

                results.append(result)

                quality_results.append(
                    {
                        "dataset": dataset,
                        "file_type": file_type,
                        "profile": profile,
                    }
                )

        duration = (
            time.perf_counter()
            - pipeline_start
        )

        report_path = generate_transformation_report(
            results
        )

        quality_path = generate_quality_report(
            quality_results
        )

        summary_path = generate_summary(
            results,
            duration,
        )

        logger.info("=" * 75)
        logger.info("TRANSFORMATION SUMMARY")
        logger.info("=" * 75)

        for result in results:

            logger.info(
                "%s | %s | rows=%s | chunks=%s",
                result["dataset"],
                result["file_type"],
                result["transformed_rows"],
                result["chunks"],
            )

        logger.info(
            "Files transformed: %s",
            len(results),
        )

        logger.info(
            "Transformation report: %s",
            report_path,
        )

        logger.info(
            "Quality report: %s",
            quality_path,
        )

        logger.info(
            "Summary: %s",
            summary_path,
        )

        logger.info(
            "Pipeline duration: %.2f seconds",
            duration,
        )

        logger.info(
            "UNESCO UIS TRANSFORMATION COMPLETED SUCCESSFULLY"
        )

    except Exception:

        logger.exception(
            "UNESCO UIS TRANSFORMATION FAILED"
        )

        raise


# ============================================================
# 23. ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()