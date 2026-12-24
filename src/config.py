"""
============================================================
GLOBAL EDUCATION ANALYTICS
============================================================

Module:
    src/config.py

Description:
    Central configuration for the UNESCO UIS
    Global Education Analytics project.

Datasets:
    1. SDG - Sustainable Development Goals
    2. OPRI - UNESCO UIS education indicators

Source:
    UNESCO Institute for Statistics (UIS)

Data release:
    November 2026

Responsibilities:
    - Project directory configuration
    - Dataset file paths
    - Expected CSV schemas
    - Dataset inventory validation
    - CSV encoding configuration
    - Chunk processing configuration
    - PostgreSQL configuration
    - Logging configuration
    - Output directory creation
    - Environment variable management

Important:
    - Raw datasets are never modified.
    - SDG and OPRI remain separate.
    - Large CSV files are processed in chunks.
    - Database credentials are never printed.
    - No database connection is established here.
    - No raw data is loaded entirely into memory.

============================================================
"""

import os
import sys
import csv
import logging

from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv


# ============================================================
# 1. PROJECT ROOT
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SRC_DIR = PROJECT_ROOT / "src"

SQL_DIR = PROJECT_ROOT / "sql"

DATA_DIR = PROJECT_ROOT / "data"

RAW_DATA_DIR = DATA_DIR / "raw"

PROCESSED_DATA_DIR = DATA_DIR / "processed"

DASHBOARD_DIR = PROJECT_ROOT / "dashboard"

LOGS_DIR = PROJECT_ROOT / "logs"

TESTS_DIR = PROJECT_ROOT / "tests"


# ============================================================
# 2. DATASET DIRECTORIES
# ============================================================

SDG_RAW_DIR = RAW_DATA_DIR / "SDG"

OPRI_RAW_DIR = RAW_DATA_DIR / "OPRI"

SDG_PROCESSED_DIR = PROCESSED_DATA_DIR / "SDG"

OPRI_PROCESSED_DIR = PROCESSED_DATA_DIR / "OPRI"

ANALYSIS_DIR = PROCESSED_DATA_DIR / "analysis"

REPORTS_DIR = PROCESSED_DATA_DIR / "reports"

CHARTS_DIR = DASHBOARD_DIR / "charts"


# ============================================================
# 3. CREATE OUTPUT DIRECTORIES
# ============================================================

OUTPUT_DIRECTORIES = [
    PROCESSED_DATA_DIR,
    SDG_PROCESSED_DIR,
    OPRI_PROCESSED_DIR,
    ANALYSIS_DIR,
    REPORTS_DIR,
    DASHBOARD_DIR,
    CHARTS_DIR,
    LOGS_DIR,
]


def create_output_directories():
    """
    Create output directories if they do not exist.

    Raw dataset directories are never created or modified
    by this function.
    """

    for directory in OUTPUT_DIRECTORIES:

        directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# ============================================================
# 4. ENVIRONMENT VARIABLES
# ============================================================

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(
    dotenv_path=ENV_FILE,
    override=False,
)


# ============================================================
# 5. POSTGRESQL CONFIGURATION
# ============================================================

POSTGRES_HOST = os.getenv(
    "POSTGRES_HOST",
    "localhost",
)

POSTGRES_PORT = int(
    os.getenv(
        "POSTGRES_PORT",
        "5432",
    )
)

POSTGRES_DB = os.getenv(
    "POSTGRES_DB",
    "global_education_analytics",
)

POSTGRES_USER = os.getenv(
    "POSTGRES_USER",
    os.getenv("USER", "postgres"),
)

POSTGRES_PASSWORD = os.getenv(
    "POSTGRES_PASSWORD",
    "",
)

POSTGRES_SCHEMA = os.getenv(
    "POSTGRES_SCHEMA",
    "public",
)

POSTGRES_CONNECT_TIMEOUT = 10


# ============================================================
# 6. CSV PROCESSING CONFIGURATION
# ============================================================

CSV_ENCODING = "utf-8-sig"

CSV_SEPARATOR = ","

CSV_QUOTECHAR = '"'

CSV_CHUNK_SIZE = int(
    os.getenv(
        "CSV_CHUNK_SIZE",
        "100000",
    )
)

CSV_LOW_MEMORY = False

CSV_KEEP_DEFAULT_NA = True

CSV_NA_VALUES = [
    "",
    "NULL",
    "null",
    "NaN",
    "nan",
]

CSV_OUTPUT_ENCODING = "utf-8"

CSV_OUTPUT_INDEX = False


# ============================================================
# 7. DATASET NAMES
# ============================================================

DATASET_NAMES = [
    "SDG",
    "OPRI",
]

DATA_RELEASE = "2026-November"

DATA_SOURCE = "UNESCO Institute for Statistics (UIS)"


# ============================================================
# 8. SDG FILE PATHS
# ============================================================

SDG_FILES = {

    "country":
        SDG_RAW_DIR / "SDG_COUNTRY.csv",

    "data_national":
        SDG_RAW_DIR / "SDG_DATA_NATIONAL.csv",

    "data_regional":
        SDG_RAW_DIR / "SDG_DATA_REGIONAL.csv",

    "label":
        SDG_RAW_DIR / "SDG_LABEL.csv",

    "metadata":
        SDG_RAW_DIR / "SDG_METADATA.csv",

    "region":
        SDG_RAW_DIR / "SDG_REGION.csv",

}


# ============================================================
# 9. OPRI FILE PATHS
# ============================================================

OPRI_FILES = {

    "country":
        OPRI_RAW_DIR / "OPRI_COUNTRY.csv",

    "data_national":
        OPRI_RAW_DIR / "OPRI_DATA_NATIONAL.csv",

    "data_regional":
        OPRI_RAW_DIR / "OPRI_DATA_REGIONAL.csv",

    "label":
        OPRI_RAW_DIR / "OPRI_LABEL.csv",

    "metadata":
        OPRI_RAW_DIR / "OPRI_METADATA.csv",

    "region":
        OPRI_RAW_DIR / "OPRI_REGION.csv",

}


# ============================================================
# 10. ALL DATASET FILES
# ============================================================

DATASET_FILES = {

    "SDG": SDG_FILES,

    "OPRI": OPRI_FILES,

}


# ============================================================
# 11. EXPECTED CSV SCHEMAS
# ============================================================

EXPECTED_COLUMNS = {

    "country": [
        "COUNTRY_ID",
        "COUNTRY_NAME_EN",
    ],

    "data_national": [
        "INDICATOR_ID",
        "COUNTRY_ID",
        "YEAR",
        "VALUE",
        "MAGNITUDE",
        "QUALIFIER",
    ],

    "data_regional": [
        "indicator_id",
        "region_id",
        "year",
        "value",
        "magnitude",
        "qualifier",
    ],

    "label": [
        "INDICATOR_ID",
        "INDICATOR_LABEL_EN",
    ],

    "metadata": [
        "INDICATOR_ID",
        "COUNTRY_ID",
        "YEAR",
        "TYPE",
        "METADATA",
    ],

    "region": [
        "REGION_ID",
        "COUNTRY_ID",
        "COUNTRY_NAME_EN",
    ],

}


# ============================================================
# 12. COLUMN NORMALIZATION
# ============================================================

COLUMN_RENAME_MAP = {

    "indicator_id": "INDICATOR_ID",

    "country_id": "COUNTRY_ID",

    "region_id": "REGION_ID",

    "year": "YEAR",

    "value": "VALUE",

    "magnitude": "MAGNITUDE",

    "qualifier": "QUALIFIER",

}


def normalize_column_names(df):
    """
    Normalize column names to uppercase.

    Example:
        indicator_id -> INDICATOR_ID
        region_id    -> REGION_ID

    Returns a new DataFrame without modifying the input.
    """

    normalized = df.copy()

    normalized.columns = [
        str(column).strip().upper()
        for column in normalized.columns
    ]

    if normalized.columns.duplicated().any():

        raise ValueError(
            "Duplicate column names detected "
            "after normalization."
        )

    return normalized


# ============================================================
# 13. EXPECTED DATASET ROW COUNTS
# ============================================================

EXPECTED_ROW_COUNTS = {

    "SDG": {

        "country": 241,

        "data_national": 1678896,

        "data_regional": 604301,

        "label": 3212,

        "metadata": 1736796,

        "region": 7183,

    },

    "OPRI": {

        "country": 241,

        "data_national": 5042054,

        "data_regional": 2412241,

        "label": 2029,

        "metadata": 2948371,

        "region": 7183,

    },

}


# ============================================================
# 14. DATA VALIDATION SETTINGS
# ============================================================

REQUIRED_NATIONAL_COLUMNS = [
    "INDICATOR_ID",
    "COUNTRY_ID",
    "YEAR",
    "VALUE",
    "MAGNITUDE",
    "QUALIFIER",
]

REQUIRED_REGIONAL_COLUMNS = [
    "INDICATOR_ID",
    "REGION_ID",
    "YEAR",
    "VALUE",
    "MAGNITUDE",
    "QUALIFIER",
]

REQUIRED_METADATA_COLUMNS = [
    "INDICATOR_ID",
    "COUNTRY_ID",
    "YEAR",
    "TYPE",
    "METADATA",
]

NATIONAL_KEY_COLUMNS = [
    "INDICATOR_ID",
    "COUNTRY_ID",
    "YEAR",
]

REGIONAL_KEY_COLUMNS = [
    "INDICATOR_ID",
    "REGION_ID",
    "YEAR",
]

METADATA_KEY_COLUMNS = [
    "INDICATOR_ID",
    "COUNTRY_ID",
    "YEAR",
    "TYPE",
]


# ============================================================
# 15. DATA PROCESSING SETTINGS
# ============================================================

PRESERVE_RAW_DATA = True

PRESERVE_MISSING_VALUES = True

PRESERVE_QUALIFIERS = True

PRESERVE_MAGNITUDE = True

PRESERVE_DATASET_SOURCE = True

DROP_DUPLICATES_AUTOMATICALLY = False

ENABLE_CHUNK_PROCESSING = True

ENABLE_DATA_VALIDATION = True

ENABLE_EXTRACTION_REPORTS = True


# ============================================================
# 16. LOGGING CONFIGURATION
# ============================================================

LOG_LEVEL = os.getenv(
    "LOG_LEVEL",
    "INFO",
).upper()

LOG_FORMAT = (
    "%(asctime)s | %(levelname)s | %(message)s"
)

LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

LOG_FILE = LOGS_DIR / "config.log"


def setup_logging():
    """
    Configure console and file logging.

    Avoid duplicate handlers when imported repeatedly.
    """

    LOGS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    logger = logging.getLogger(
        "global_education_config"
    )

    logger.setLevel(LOG_LEVEL)

    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
    )

    console_handler = logging.StreamHandler(
        sys.stdout
    )

    console_handler.setFormatter(
        formatter
    )

    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )

    file_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        console_handler
    )

    logger.addHandler(
        file_handler
    )

    return logger


# ============================================================
# 17. VALIDATE DATASET DIRECTORIES
# ============================================================

def validate_dataset_directories():
    """
    Verify that both raw dataset directories exist.
    """

    required_directories = [
        SDG_RAW_DIR,
        OPRI_RAW_DIR,
    ]

    for directory in required_directories:

        if not directory.exists():

            raise FileNotFoundError(
                f"Missing dataset directory: {directory}"
            )

        if not directory.is_dir():

            raise NotADirectoryError(
                f"Invalid dataset directory: {directory}"
            )

    return True


# ============================================================
# 18. VALIDATE INPUT FILES
# ============================================================

def validate_input_files():
    """
    Verify that all 12 required CSV files exist
    and are not empty.
    """

    validated_files = []

    for dataset_name, files in DATASET_FILES.items():

        for file_type, path in files.items():

            if not path.exists():

                raise FileNotFoundError(
                    f"Missing file: {path}"
                )

            if not path.is_file():

                raise ValueError(
                    f"Invalid file path: {path}"
                )

            if path.stat().st_size == 0:

                raise ValueError(
                    f"Empty CSV file: {path}"
                )

            validated_files.append(
                {
                    "dataset": dataset_name,
                    "file_type": file_type,
                    "path": str(path),
                    "size_bytes": path.stat().st_size,
                }
            )

    return validated_files


# ============================================================
# 19. VALIDATE CSV HEADERS
# ============================================================

def validate_csv_headers():
    """
    Validate CSV column names without loading
    the full datasets into memory.
    """

    validated_headers = []

    for dataset_name, files in DATASET_FILES.items():

        for file_type, path in files.items():

            with path.open(
                "r",
                encoding=CSV_ENCODING,
                newline="",
            ) as file:

                reader = csv.reader(
                    file,
                    delimiter=CSV_SEPARATOR,
                    quotechar=CSV_QUOTECHAR,
                )

                actual_columns = next(
                    reader,
                    None,
                )

            if actual_columns is None:

                raise ValueError(
                    f"Missing CSV header: {path}"
                )

            actual_columns = [
                column.strip()
                for column in actual_columns
            ]

            expected_columns = EXPECTED_COLUMNS[
                file_type
            ]

            if actual_columns != expected_columns:

                raise ValueError(
                    f"Invalid columns in {path.name}\n"
                    f"Expected: {expected_columns}\n"
                    f"Actual: {actual_columns}"
                )

            validated_headers.append(
                {
                    "dataset": dataset_name,
                    "file_type": file_type,
                    "columns": len(actual_columns),
                }
            )

    return validated_headers


# ============================================================
# 20. VALIDATE PROCESSING SETTINGS
# ============================================================

def validate_processing_settings():
    """
    Validate chunk size and PostgreSQL configuration.
    """

    if CSV_CHUNK_SIZE <= 0:

        raise ValueError(
            "CSV_CHUNK_SIZE must be greater than zero."
        )

    if not 1 <= POSTGRES_PORT <= 65535:

        raise ValueError(
            "POSTGRES_PORT must be between 1 and 65535."
        )

    if not POSTGRES_DB.strip():

        raise ValueError(
            "POSTGRES_DB cannot be empty."
        )

    if not POSTGRES_USER.strip():

        raise ValueError(
            "POSTGRES_USER cannot be empty."
        )

    return True


# ============================================================
# 21. DATASET INVENTORY
# ============================================================

def get_dataset_inventory():
    """
    Return dataset metadata using the previously
    verified row counts.

    Important:
        Expected rows are reference values.
        This function does not recount the CSV files.
    """

    inventory = []

    for dataset_name, files in DATASET_FILES.items():

        for file_type, path in files.items():

            size_bytes = path.stat().st_size

            expected_rows = EXPECTED_ROW_COUNTS[
                dataset_name
            ][file_type]

            inventory.append(
                {
                    "dataset": dataset_name,
                    "file_type": file_type,
                    "filename": path.name,
                    "expected_rows": expected_rows,
                    "size_mb": round(
                        size_bytes / (1024 ** 2),
                        2,
                    ),
                }
            )

    return inventory


# ============================================================
# 22. DISPLAY CONFIGURATION
# ============================================================

def display_configuration():
    """
    Display configuration without exposing passwords.
    """

    print()
    print("=" * 75)
    print("GLOBAL EDUCATION ANALYTICS")
    print("UNESCO UIS - PROJECT CONFIGURATION")
    print("=" * 75)

    print()
    print("PROJECT")
    print("-" * 75)

    print(f"Root: {PROJECT_ROOT}")
    print(f"Raw data: {RAW_DATA_DIR}")
    print(f"Processed data: {PROCESSED_DATA_DIR}")

    print()
    print("DATASETS")
    print("-" * 75)

    print(f"Source: {DATA_SOURCE}")
    print(f"Release: {DATA_RELEASE}")
    print(f"Datasets: {', '.join(DATASET_NAMES)}")

    print()
    print("CSV PROCESSING")
    print("-" * 75)

    print(f"Encoding: {CSV_ENCODING}")
    print(f"Separator: {CSV_SEPARATOR}")
    print(f"Chunk size: {CSV_CHUNK_SIZE:,}")
    print(f"Chunk processing: {ENABLE_CHUNK_PROCESSING}")

    print()
    print("POSTGRESQL")
    print("-" * 75)

    print(f"Host: {POSTGRES_HOST}")
    print(f"Port: {POSTGRES_PORT}")
    print(f"Database: {POSTGRES_DB}")
    print(f"User: {POSTGRES_USER}")
    print(f"Schema: {POSTGRES_SCHEMA}")
    print("Password: [HIDDEN]")

    print()
    print("DATASET INVENTORY")
    print("-" * 75)

    inventory = get_dataset_inventory()

    for item in inventory:

        print(
            f"{item['dataset']:5} | "
            f"{item['file_type']:15} | "
            f"rows={item['expected_rows']:>10,} | "
            f"size={item['size_mb']:>8.2f} MiB"
        )

    print()
    print("=" * 75)
    print("CONFIGURATION READY")
    print("=" * 75)


# ============================================================
# 23. MAIN VALIDATION
# ============================================================

def validate_configuration():
    """
    Run all configuration checks.

    Does not:
        - Modify raw data
        - Load full datasets
        - Connect to PostgreSQL
        - Execute ETL transformations
    """

    create_output_directories()

    logger = setup_logging()

    logger.info(
        "Starting UNESCO UIS configuration validation"
    )

    validate_processing_settings()

    logger.info(
        "Processing settings validated"
    )

    validate_dataset_directories()

    logger.info(
        "Dataset directories validated"
    )

    files = validate_input_files()

    logger.info(
        "%s required CSV files validated",
        len(files),
    )

    headers = validate_csv_headers()

    logger.info(
        "%s CSV schemas validated",
        len(headers),
    )

    display_configuration()

    logger.info(
        "UNESCO UIS configuration completed successfully"
    )

    return True


# ============================================================
# 24. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    validate_configuration()