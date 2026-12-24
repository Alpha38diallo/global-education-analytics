"""
============================================================
GLOBAL EDUCATION ANALYTICS
UNESCO UIS - DATA EXTRACTION PIPELINE
============================================================

Module:
    src/extract.py

Description:
    Extract, validate and standardize UNESCO UIS CSV datasets.

Datasets:
    1. SDG
    2. OPRI

Features:
    - Extract 12 CSV files
    - Chunk-based processing
    - Column name normalization
    - Source dataset tracking
    - Schema validation
    - Row count validation
    - Missing value profiling
    - Duplicate identifier detection
    - CSV export
    - Extraction reports
    - Logging
    - Error handling

Important:
    - Raw datasets are never modified.
    - SDG and OPRI remain separate.
    - Large CSV files are never loaded fully into memory.
    - Missing values are preserved.
    - Magnitude and qualifier columns are preserved.
    - No PostgreSQL connection is established here.
    - Extraction does not perform business transformations.

============================================================
"""

import sys
import time
import logging
import csv

from pathlib import Path
from datetime import datetime, timezone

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

LOG_FILE = LOGS_DIR / "extraction.log"

logger = logging.getLogger(
    "global_education_extract"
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

    file_handler.setFormatter(
        formatter
    )

    console_handler = logging.StreamHandler(
        sys.stdout
    )

    console_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        file_handler
    )

    logger.addHandler(
        console_handler
    )


# ============================================================
# 3. EXTRACTION CONFIGURATION
# ============================================================

CHUNK_SIZE = config.CSV_CHUNK_SIZE

CSV_ENCODING = config.CSV_ENCODING

CSV_SEPARATOR = config.CSV_SEPARATOR

OUTPUT_ENCODING = config.CSV_OUTPUT_ENCODING

EXPECTED_ROW_COUNTS = config.EXPECTED_ROW_COUNTS

DATASET_FILES = config.DATASET_FILES

EXPECTED_COLUMNS = config.EXPECTED_COLUMNS


# ============================================================
# 4. OUTPUT FILE CONFIGURATION
# ============================================================

def get_output_path(dataset_name, file_type):

    output_directory = (
        PROCESSED_DIR / dataset_name / "extracted"
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    filename = (
        f"{dataset_name.lower()}_{file_type}_extracted.csv"
    )

    return output_directory / filename


# ============================================================
# 5. REQUIRED COLUMN VALIDATION
# ============================================================

def validate_columns(
    df,
    dataset_name,
    file_type,
):

    expected_columns = [
        column.upper()
        for column in EXPECTED_COLUMNS[file_type]
    ]

    actual_columns = list(
        df.columns
    )

    if actual_columns != expected_columns:

        raise ValueError(
            f"{dataset_name}/{file_type}: "
            f"invalid columns.\n"
            f"Expected: {expected_columns}\n"
            f"Actual: {actual_columns}"
        )


# ============================================================
# 6. NORMALIZE COLUMN NAMES
# ============================================================

def normalize_columns(df):

    normalized = config.normalize_column_names(
        df
    )

    return normalized


# ============================================================
# 7. ADD SOURCE INFORMATION
# ============================================================

def add_source_columns(
    df,
    dataset_name,
):

    result = df.copy()

    result["SOURCE_DATASET"] = dataset_name

    return result


# ============================================================
# 8. MISSING VALUE PROFILE
# ============================================================

def update_missing_profile(
    df,
    missing_profile,
):

    missing_counts = df.isna().sum()

    for column, count in missing_counts.items():

        missing_profile[column] = (
            missing_profile.get(column, 0)
            + int(count)
        )

    return missing_profile


# ============================================================
# 9. DUPLICATE IDENTIFIER CHECK
# ============================================================

def get_key_columns(file_type):

    key_map = {

        "country": [
            "COUNTRY_ID",
        ],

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

        "label": [
            "INDICATOR_ID",
        ],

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

    return key_map.get(
        file_type,
        []
    )


def count_chunk_duplicates(
    df,
    file_type,
):

    key_columns = get_key_columns(
        file_type
    )

    if not key_columns:
        return 0

    if not all(
        column in df.columns
        for column in key_columns
    ):
        return 0

    duplicates = df.duplicated(
        subset=key_columns,
        keep="first",
    ).sum()

    return int(
        duplicates
    )


# ============================================================
# 10. EXTRACT SINGLE CSV FILE
# ============================================================

def extract_csv(
    dataset_name,
    file_type,
    input_path,
):

    logger.info("-" * 75)

    logger.info(
        "Extracting %s | %s",
        dataset_name,
        file_type,
    )

    start_time = time.perf_counter()

    output_path = get_output_path(
        dataset_name,
        file_type,
    )

    expected_rows = EXPECTED_ROW_COUNTS[
        dataset_name
    ][file_type]

    total_rows = 0

    total_chunks = 0

    total_duplicates = 0

    missing_profile = {}

    first_chunk = True

    # Remove previous output to avoid duplicate appends.
    if output_path.exists():
        output_path.unlink()

    reader = pd.read_csv(
        input_path,
        chunksize=CHUNK_SIZE,
        encoding=CSV_ENCODING,
        sep=CSV_SEPARATOR,
        low_memory=False,
    )

    for chunk in reader:

        total_chunks += 1

        chunk = normalize_columns(
            chunk
        )

        validate_columns(
            chunk,
            dataset_name,
            file_type,
        )

        total_duplicates += count_chunk_duplicates(
            chunk,
            file_type,
        )

        chunk = add_source_columns(
            chunk,
            dataset_name,
        )

        missing_profile = update_missing_profile(
            chunk,
            missing_profile,
        )

        chunk.to_csv(
            output_path,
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

        total_rows += len(chunk)

        logger.info(
            "%s/%s | chunk=%s | rows=%s | total=%s",
            dataset_name,
            file_type,
            total_chunks,
            len(chunk),
            total_rows,
        )

    if total_rows != expected_rows:

        raise ValueError(
            f"{dataset_name}/{file_type}: "
            f"expected {expected_rows:,} rows, "
            f"found {total_rows:,}"
        )

    duration = (
        time.perf_counter() - start_time
    )

    logger.info(
        "%s/%s extraction completed | "
        "rows=%s | chunks=%s | %.2fs",
        dataset_name,
        file_type,
        total_rows,
        total_chunks,
        duration,
    )

    return {

        "dataset": dataset_name,

        "file_type": file_type,

        "input_file": str(
            input_path.relative_to(
                PROJECT_ROOT
            )
        ),

        "output_file": str(
            output_path.relative_to(
                PROJECT_ROOT
            )
        ),

        "expected_rows": expected_rows,

        "extracted_rows": total_rows,

        "chunks": total_chunks,

        "duplicate_keys_within_chunks":
            total_duplicates,

        "missing_values_total": sum(
            missing_profile.values()
        ),

        "duration_seconds": round(
            duration,
            2,
        ),

        "status": "SUCCESS",

        "extracted_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

    }, missing_profile


# ============================================================
# 11. GENERATE EXTRACTION REPORT
# ============================================================

def generate_extraction_report(
    results,
):

    report_path = (
        REPORTS_DIR
        / "extraction_report.csv"
    )

    report = pd.DataFrame(
        results
    )

    report.to_csv(
        report_path,
        index=False,
        encoding="utf-8",
    )

    logger.info(
        "Extraction report saved: %s",
        report_path,
    )

    return report_path


# ============================================================
# 12. GENERATE MISSING VALUE REPORT
# ============================================================

def generate_missing_report(
    missing_results,
):

    rows = []

    for item in missing_results:

        dataset_name = item["dataset"]

        file_type = item["file_type"]

        profile = item["profile"]

        for column, count in profile.items():

            rows.append(
                {
                    "dataset": dataset_name,
                    "file_type": file_type,
                    "column": column,
                    "missing_values": count,
                }
            )

    report = pd.DataFrame(
        rows
    )

    report_path = (
        REPORTS_DIR
        / "extraction_missing_values.csv"
    )

    report.to_csv(
        report_path,
        index=False,
        encoding="utf-8",
    )

    logger.info(
        "Missing value report saved: %s",
        report_path,
    )

    return report_path


# ============================================================
# 13. GENERATE SUMMARY
# ============================================================

def generate_summary(
    results,
    duration,
):

    summary_path = (
        REPORTS_DIR
        / "extraction_summary.txt"
    )

    total_rows = sum(
        item["extracted_rows"]
        for item in results
    )

    total_chunks = sum(
        item["chunks"]
        for item in results
    )

    lines = [

        "=" * 75,

        "GLOBAL EDUCATION ANALYTICS",

        "UNESCO UIS - EXTRACTION SUMMARY",

        "=" * 75,

        "",

        f"Datasets: SDG, OPRI",

        f"Files extracted: {len(results)}",

        f"Total extracted rows: {total_rows:,}",

        f"Total chunks processed: {total_chunks:,}",

        f"Chunk size: {CHUNK_SIZE:,}",

        f"Duration: {duration:.2f} seconds",

        "",

        "FILE RESULTS",

        "-" * 75,

    ]

    for item in results:

        lines.append(
            f"{item['dataset']:5} | "
            f"{item['file_type']:15} | "
            f"rows={item['extracted_rows']:>10,} | "
            f"chunks={item['chunks']:>4} | "
            f"status={item['status']}"
        )

    lines.extend(
        [
            "",
            "=" * 75,
            "EXTRACTION COMPLETED SUCCESSFULLY",
            "=" * 75,
        ]
    )

    summary_path.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    logger.info(
        "Extraction summary saved: %s",
        summary_path,
    )

    return summary_path


# ============================================================
# 14. MAIN EXTRACTION PIPELINE
# ============================================================

def main():

    pipeline_start = time.perf_counter()

    logger.info("=" * 75)

    logger.info(
        "GLOBAL EDUCATION ANALYTICS"
    )

    logger.info(
        "UNESCO UIS - DATA EXTRACTION PIPELINE"
    )

    logger.info("=" * 75)

    try:

        # Validate project configuration.
        config.validate_dataset_directories()

        config.validate_input_files()

        config.validate_csv_headers()

        config.validate_processing_settings()

        logger.info(
            "Input configuration validated"
        )

        results = []

        missing_results = []

        for dataset_name in config.DATASET_NAMES:

            files = DATASET_FILES[
                dataset_name
            ]

            for file_type, input_path in files.items():

                result, missing_profile = extract_csv(
                    dataset_name,
                    file_type,
                    input_path,
                )

                results.append(
                    result
                )

                missing_results.append(
                    {
                        "dataset": dataset_name,
                        "file_type": file_type,
                        "profile": missing_profile,
                    }
                )

        duration = (
            time.perf_counter()
            - pipeline_start
        )

        report_path = generate_extraction_report(
            results
        )

        missing_report_path = generate_missing_report(
            missing_results
        )

        summary_path = generate_summary(
            results,
            duration,
        )

        logger.info("=" * 75)

        logger.info(
            "EXTRACTION SUMMARY"
        )

        logger.info("=" * 75)

        for result in results:

            logger.info(
                "%s | %s | rows=%s | chunks=%s",
                result["dataset"],
                result["file_type"],
                result["extracted_rows"],
                result["chunks"],
            )

        logger.info(
            "Files extracted: %s",
            len(results),
        )

        logger.info(
            "Extraction report: %s",
            report_path,
        )

        logger.info(
            "Missing values report: %s",
            missing_report_path,
        )

        logger.info(
            "Summary report: %s",
            summary_path,
        )

        logger.info(
            "Pipeline duration: %.2f seconds",
            duration,
        )

        logger.info(
            "UNESCO UIS EXTRACTION COMPLETED SUCCESSFULLY"
        )

    except Exception:

        logger.exception(
            "UNESCO UIS EXTRACTION FAILED"
        )

        raise


# ============================================================
# 15. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()
