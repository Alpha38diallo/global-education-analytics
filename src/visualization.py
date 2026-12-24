"""
============================================================
GLOBAL EDUCATION ANALYTICS
UNESCO UIS - CORRECTED VISUALIZATION PIPELINE
============================================================

Module:
    src/visualization.py

Datasets:
    SDG
    OPRI

Source:
    UNESCO Institute for Statistics
    November 2026 release

Description:
    Generate 15 professional visualizations from
    validated PostgreSQL analysis CSV exports.

Features:
    - 15 PNG charts
    - 300 DPI
    - Improved titles and subtitles
    - Numerical annotations
    - Observation-count annotations
    - Historical coverage warnings
    - Indicator-specific units
    - Country reference years
    - Statistical outlier analysis
    - Individual chart generation
    - CSV and TXT reports
    - Logging
    - Error handling

Important:
    - Raw datasets are never modified.
    - PostgreSQL tables are never modified.
    - Analysis CSV files are never modified.
    - Missing values are never invented.
    - Existing PNG files are replaced on rerun.
    - Statistical outliers are not automatically errors.

============================================================
"""

import argparse
import logging
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from matplotlib.ticker import (
    FuncFormatter,
    MaxNLocator,
)
from matplotlib.patches import Patch


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ANALYSIS_DIR = (
    PROJECT_ROOT / "data" / "processed" / "analysis"
)

REPORTS_DIR = (
    PROJECT_ROOT / "data" / "processed" / "reports"
)

CHARTS_DIR = (
    PROJECT_ROOT / "dashboard" / "charts"
)

LOGS_DIR = PROJECT_ROOT / "logs"

LOG_FILE = LOGS_DIR / "visualization.log"

REPORT_FILE = (
    REPORTS_DIR / "visualization_report.csv"
)

SUMMARY_FILE = (
    REPORTS_DIR / "visualization_summary.txt"
)


# ============================================================
# 2. CONFIGURATION
# ============================================================

EXPECTED_CHARTS = 15

DPI = 300

PRIMARY = "#2563EB"
SECONDARY = "#0F766E"
PURPLE = "#7C3AED"
ORANGE = "#F59E0B"
RED = "#DC2626"
CYAN = "#0891B2"
DARK = "#1F2937"
MUTED = "#64748B"
GRID = "#E5E7EB"

PALETTE = [
    PRIMARY,
    SECONDARY,
    ORANGE,
    PURPLE,
    RED,
    CYAN,
]

SOURCE = (
    "Source: UNESCO UIS | "
    "SDG & OPRI | November 2026 release"
)

MIN_OBSERVATIONS_WARNING = 3

LOW_COVERAGE_RATIO = 0.50

REFERENCE_YEAR = 2024


# ============================================================
# 3. CHART NAMES
# ============================================================

CHART_NAMES = {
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

INPUT_FILES = {
    number: ANALYSIS_DIR / f"{number:02d}_{name}.csv"
    for number, name in CHART_NAMES.items()
}


# ============================================================
# 4. INDICATOR METADATA
# ============================================================

INDICATORS = {
    "CR.1": {
        "label": "Primary completion",
        "unit": "Completion rate (%)",
    },
    "GER.1": {
        "label": "Primary gross enrollment",
        "unit": "Gross enrollment rate (%)",
    },
    "GER.1.GPIA": {
        "label": "Adjusted gender parity",
        "unit": "Adjusted parity index",
    },
    "LR.AG15T24": {
        "label": "Youth literacy",
        "unit": "Literacy rate (%)",
    },
    "LR.AG15T24.F": {
        "label": "Female youth literacy",
        "unit": "Female literacy rate (%)",
    },
    "XGDP.FSGOV": {
        "label": "Public education expenditure",
        "unit": "Education expenditure (% GDP)",
    },
}


# ============================================================
# 5. DIRECTORIES AND LOGGING
# ============================================================

def create_directories():

    for directory in [
        CHARTS_DIR,
        REPORTS_DIR,
        LOGS_DIR,
    ]:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )


def configure_logging():

    create_directories()

    logger = logging.getLogger(
        "global_education_visualization"
    )

    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)

    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )

    file_handler.setFormatter(formatter)

    logger.addHandler(console)
    logger.addHandler(file_handler)

    return logger


LOGGER = configure_logging()


# ============================================================
# 6. VISUAL STYLE
# ============================================================

def configure_style():

    sns.set_theme(
        style="whitegrid",
        context="notebook",
    )

    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "axes.edgecolor": GRID,
        "axes.labelcolor": DARK,
        "text.color": DARK,
        "xtick.color": DARK,
        "ytick.color": DARK,
        "axes.titlesize": 14,
        "axes.labelsize": 11,
        "font.size": 10,
        "legend.fontsize": 9,
        "grid.alpha": 0.25,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.dpi": DPI,
    })


# ============================================================
# 7. DATA LOADING
# ============================================================

def load_analysis(number, required_columns=None):

    path = INPUT_FILES[number]

    if not path.is_file():
        raise FileNotFoundError(
            f"Missing analysis CSV: {path}"
        )

    df = pd.read_csv(
        path,
        encoding="utf-8-sig",
        low_memory=False,
    )

    if df.empty:
        raise ValueError(
            f"Empty analysis CSV: {path.name}"
        )

    if df.columns.duplicated().any():
        raise ValueError(
            f"Duplicate columns: {path.name}"
        )

    if required_columns:

        missing = (
            set(required_columns) - set(df.columns)
        )

        if missing:
            raise ValueError(
                f"{path.name}: missing columns "
                f"{sorted(missing)}"
            )

    LOGGER.info(
        "Loaded %s | rows=%s | columns=%s",
        path.name,
        len(df),
        len(df.columns),
    )

    return df


def numeric(df, columns):

    df = df.copy()

    for column in columns:

        if column not in df.columns:
            raise ValueError(
                f"Missing numeric column: {column}"
            )

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        ).replace(
            [np.inf, -np.inf],
            np.nan,
        )

    return df


def require_data(df, name):

    if df.empty:
        raise ValueError(
            f"No valid observations for {name}"
        )


def country_labels(df):

    df = df.copy()

    names = (
        df["country_name_en"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    codes = (
        df["country_id"]
        .fillna("Unknown")
        .astype(str)
    )

    df["country_label"] = np.where(
        names.ne(""),
        names,
        codes,
    )

    return df


def country_key(df):

    return (
        df["country_id"]
        .fillna("")
        .astype(str)
        .str.upper()
        .str.strip()
    )


# ============================================================
# 8. FIGURE HELPERS
# ============================================================

def figure(width=13, height=8):

    fig, ax = plt.subplots(
        figsize=(width, height)
    )

    return fig, ax


def title(ax, heading, subtitle=None):

    ax.set_title("")

    ax.text(
        0,
        1.105,
        heading,
        transform=ax.transAxes,
        fontsize=16,
        fontweight="bold",
        ha="left",
        va="bottom",
        clip_on=False,
    )

    if subtitle:

        ax.text(
            0,
            1.055,
            subtitle,
            transform=ax.transAxes,
            fontsize=10,
            color=MUTED,
            ha="left",
            va="bottom",
            clip_on=False,
        )


def footer(fig, note=None):

    text_value = SOURCE

    if note:
        text_value += f" | {note}"

    fig.text(
        0.015,
        0.012,
        text_value,
        fontsize=8,
        color=MUTED,
        ha="left",
    )


def style_axis(ax, axis="x"):

    ax.grid(
        axis=axis,
        alpha=0.25,
    )

    ax.set_axisbelow(True)

    sns.despine(ax=ax)


def finish(fig, number):

    filename = (
        f"{number:02d}_{CHART_NAMES[number]}.png"
    )

    output_path = CHARTS_DIR / filename

    fig.savefig(
        output_path,
        dpi=DPI,
        bbox_inches="tight",
        pad_inches=0.35,
        facecolor="white",
    )

    plt.close(fig)

    if not output_path.is_file():
        raise FileNotFoundError(output_path)

    if output_path.stat().st_size == 0:
        raise ValueError(
            f"Empty PNG: {output_path}"
        )

    LOGGER.info(
        "Saved: %s",
        output_path,
    )

    return output_path


def annotate_bars(
    ax,
    bars,
    values,
    decimals=1,
    suffix="",
):

    labels = [
        f"{value:,.{decimals}f}{suffix}"
        for value in values
    ]

    ax.bar_label(
        bars,
        labels=labels,
        padding=4,
        fontsize=8,
    )


def horizontal_chart(
    ax,
    labels,
    values,
    colors,
    decimals=1,
    suffix="",
):

    values = np.asarray(
        values,
        dtype=float,
    )

    if not np.isfinite(values).all():
        raise ValueError(
            "Non-finite chart values detected"
        )

    bars = ax.barh(
        labels,
        values,
        color=colors,
        height=0.72,
    )

    annotate_bars(
        ax,
        bars,
        values,
        decimals,
        suffix,
    )

    minimum = min(
        0.0,
        float(values.min()),
    )

    maximum = max(
        0.0,
        float(values.max()),
    )

    span = max(
        maximum - minimum,
        1.0,
    )

    ax.set_xlim(
        minimum - span * 0.02,
        maximum + span * 0.16,
    )

    style_axis(ax)

    return bars


def prepare_country_ranking(
    number,
    value_column,
    count=15,
):

    df = load_analysis(
        number,
        [
            "country_id",
            "country_name_en",
            value_column,
        ],
    )

    df = numeric(
        df,
        [value_column],
    )

    df = country_labels(df)

    df = df.dropna(
        subset=[value_column]
    )

    require_data(
        df,
        CHART_NAMES[number],
    )

    df = (
        df.sort_values(
            [value_column, "country_label"],
            ascending=[False, True],
        )
        .head(count)
        .sort_values(
            [value_column, "country_label"],
            ascending=[True, False],
        )
    )

    return df


def average_country_chart(
    number,
    value_column,
    heading,
    subtitle,
    xlabel,
    color,
    decimals=2,
):

    df = prepare_country_ranking(
        number,
        value_column,
    )

    if "observations" not in df.columns:
        raise ValueError(
            f"Analysis {number:02d} has no "
            "observations column"
        )

    df = numeric(
        df,
        ["observations"],
    )

    fig, ax = figure(
        height=9.5
    )

    labels = []
    colors = []

    for row in df.itertuples():

        count = int(row.observations)

        labels.append(
            f"{row.country_label} (n={count})"
        )

        if count < MIN_OBSERVATIONS_WARNING:
            colors.append(ORANGE)
        else:
            colors.append(color)

    horizontal_chart(
        ax,
        labels,
        df[value_column],
        colors,
        decimals=decimals,
    )

    ax.set_xlabel(xlabel)

    title(
        ax,
        heading,
        subtitle,
    )

    footer(
        fig,
        "n = available observations; "
        "orange = fewer than 3",
    )

    return finish(fig, number)


# ============================================================
# CHART 01
# DATASET OBSERVATION COUNTS
# ============================================================

def chart_01():

    df = load_analysis(
        1,
        [
            "dataset",
            "national_observations",
            "regional_observations",
        ],
    )

    df = numeric(
        df,
        [
            "national_observations",
            "regional_observations",
        ],
    )

    df = df.sort_values("dataset")

    fig, ax = figure()

    x = np.arange(len(df))

    national = df[
        "national_observations"
    ].to_numpy(dtype=float)

    regional = df[
        "regional_observations"
    ].to_numpy(dtype=float)

    ax.bar(
        x,
        national,
        color=PRIMARY,
        label="National",
    )

    ax.bar(
        x,
        regional,
        bottom=national,
        color=SECONDARY,
        label="Regional",
    )

    totals = national + regional

    for i, total in enumerate(totals):

        ax.text(
            i,
            total + max(totals) * 0.015,
            f"{int(total):,}",
            ha="center",
            fontweight="bold",
            fontsize=10,
        )

    ax.set_xticks(x)

    ax.set_xticklabels(
        df["dataset"]
    )

    ax.set_ylabel(
        "Number of observations"
    )

    ax.set_ylim(
        0,
        max(totals) * 1.13,
    )

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, _: f"{value / 1e6:.1f}M"
        )
    )

    title(
        ax,
        "UNESCO Dataset Observation Counts",
        "National and regional education observations",
    )

    ax.legend(
        frameon=False,
        loc="upper right",
    )

    style_axis(ax, "y")

    footer(
        fig,
        "Excludes metadata and reference tables",
    )

    return finish(fig, 1)


# ============================================================
# CHART 02
# TEMPORAL COVERAGE
# ============================================================

def chart_02():

    df = load_analysis(
        2,
        [
            "dataset",
            "indicator_id",
            "first_year",
            "last_year",
        ],
    )

    df = numeric(
        df,
        ["first_year", "last_year"],
    )

    df = df.dropna(
        subset=["first_year", "last_year"]
    )

    require_data(
        df,
        "temporal_coverage",
    )

    df["label"] = (
        df["dataset"].astype(str)
        + " | "
        + df["indicator_id"].astype(str)
    )

    df = df.sort_values(
        ["first_year", "label"]
    )

    fig, ax = figure(
        height=8
    )

    for position, row in enumerate(
        df.itertuples()
    ):

        color = (
            PRIMARY
            if row.dataset == "SDG"
            else SECONDARY
        )

        ax.hlines(
            position,
            row.first_year,
            row.last_year,
            color=color,
            linewidth=7,
            alpha=0.85,
        )

        ax.scatter(
            [row.first_year, row.last_year],
            [position, position],
            color=color,
            s=35,
            zorder=3,
        )

        ax.text(
            row.first_year - 1,
            position,
            str(int(row.first_year)),
            ha="right",
            va="center",
            fontsize=8,
        )

        ax.text(
            row.last_year + 1,
            position,
            str(int(row.last_year)),
            ha="left",
            va="center",
            fontsize=8,
        )

    ax.set_yticks(
        np.arange(len(df))
    )

    ax.set_yticklabels(
        df["label"]
    )

    ax.set_xlim(
        df["first_year"].min() - 8,
        df["last_year"].max() + 8,
    )

    ax.set_xlabel("Year")

    ax.xaxis.set_major_locator(
        MaxNLocator(
            integer=True,
            nbins=9,
        )
    )

    ax.plot(
        [],
        [],
        color=PRIMARY,
        linewidth=5,
        label="SDG",
    )

    ax.plot(
        [],
        [],
        color=SECONDARY,
        linewidth=5,
        label="OPRI",
    )

    ax.legend(
        frameon=False,
        loc="upper right",
        bbox_to_anchor=(0.5, -0.12),
        ncol=2,
    )

    title(
        ax,
        "Temporal Coverage of Education Indicators",
        "First and last available years by indicator",
    )

    style_axis(ax)

    footer(
        fig,
        "Endpoints do not imply complete annual coverage",
    )

    return finish(fig, 2)


# ============================================================
# CHART 03
# COUNTRY COVERAGE
# ============================================================

def chart_03():

    df = load_analysis(
        3,
        [
            "dataset",
            "indicator_id",
            "countries_covered",
        ],
    )

    df = numeric(
        df,
        ["countries_covered"],
    )

    df = df.dropna(
        subset=["countries_covered"]
    )

    df["label"] = (
        df["dataset"].astype(str)
        + " | "
        + df["indicator_id"].astype(str)
    )

    df = df.sort_values(
        "countries_covered"
    )

    colors = [
        PRIMARY if dataset == "SDG"
        else SECONDARY
        for dataset in df["dataset"]
    ]

    fig, ax = figure()

    horizontal_chart(
        ax,
        df["label"],
        df["countries_covered"],
        colors,
        decimals=0,
    )

    ax.set_xlabel(
        "Number of countries"
    )

    title(
        ax,
        "Country Coverage by Education Indicator",
        "Geographical coverage, 2000-2026",
    )

    ax.legend(
        handles=[
            Patch(color=PRIMARY, label="SDG"),
            Patch(color=SECONDARY, label="OPRI"),
        ],
        frameon=False,
        loc="lower right",
    )

    footer(fig)

    return finish(fig, 3)


# ============================================================
# CHART 04
# PRIMARY COMPLETION RATE
# ============================================================

def chart_04():

    return average_country_chart(
        4,
        "average_completion_rate",
        "Top 15 Countries by Primary Completion Rate",
        "Historical average of available observations",
        "Average completion rate (%)",
        PRIMARY,
        decimals=2,
    )


# ============================================================
# CHART 05
# YOUTH LITERACY RATE
# ============================================================

def chart_05():

    return average_country_chart(
        5,
        "average_youth_literacy_rate",
        "Top 15 Countries by Youth Literacy",
        "Population aged 15-24 | Historical averages",
        "Average youth literacy rate (%)",
        SECONDARY,
        decimals=2,
    )


# ============================================================
# CHART 06
# FEMALE YOUTH LITERACY
# ============================================================

def chart_06():

    return average_country_chart(
        6,
        "average_female_literacy_rate",
        "Top 15 Countries by Female Youth Literacy",
        "Women aged 15-24 | Historical averages",
        "Average female literacy rate (%)",
        PURPLE,
        decimals=2,
    )


# ============================================================
# CHART 07
# PUBLIC EDUCATION EXPENDITURE
# ============================================================

def chart_07():

    df = prepare_country_ranking(
        7,
        "average_education_expenditure_pct",
    )

    df = numeric(
        df,
        ["observations"],
    )

    labels = []
    colors = []

    for row in df.itertuples():

        count = int(row.observations)

        labels.append(
            f"{row.country_label} (n={count})"
        )

        if count < MIN_OBSERVATIONS_WARNING:
            colors.append(RED)
        else:
            colors.append(ORANGE)

    fig, ax = figure(
        height=9.5
    )

    horizontal_chart(
        ax,
        labels,
        df["average_education_expenditure_pct"],
        colors,
        decimals=2,
    )

    ax.set_xlabel(
        "Average public education expenditure (% GDP)"
    )

    title(
        ax,
        "Top 15 Countries by Education Expenditure",
        "Historical averages; low-observation cases highlighted",
    )

    footer(
        fig,
        "Red = fewer than 3 observations; "
        "Zimbabwe: one 2020 value of 60.4277304",
    )

    return finish(fig, 7)


# ============================================================
# CHART 08
# PRIMARY ENROLLMENT RATE
# ============================================================

def chart_08():

    return average_country_chart(
        8,
        "average_enrollment_rate",
        "Top 15 Countries by Primary Enrollment",
        "Gross enrollment | Historical averages",
        "Average gross enrollment rate (%)",
        PRIMARY,
        decimals=2,
    )


# ============================================================
# CHART 09
# GENDER PARITY INDEX
# ============================================================

def chart_09():

    df = load_analysis(
        9,
        [
            "country_id",
            "country_name_en",
            "average_gender_parity_index",
            "distance_from_parity",
        ],
    )

    df = numeric(
        df,
        [
            "average_gender_parity_index",
            "distance_from_parity",
        ],
    )

    df = country_labels(df)

    # Holy See has 27 recorded zero observations.
    # Exclusion applies only to this comparative chart.
    # Original CSV and PostgreSQL records are preserved.

    df = df[
        country_key(df) != "VAT"
    ].copy()

    df = df.dropna(
        subset=[
            "average_gender_parity_index",
            "distance_from_parity",
        ]
    )

    require_data(
        df,
        "gender_parity_index",
    )

    df = (
        df.sort_values(
            "distance_from_parity",
            ascending=False,
        )
        .head(15)
    )

    df["deviation"] = (
        df["average_gender_parity_index"] - 1
    )

    df = df.sort_values(
        "deviation"
    )

    fig, ax = figure(
        height=9.5
    )

    colors = [
        RED if value < 0 else PRIMARY
        for value in df["deviation"]
    ]

    bars = ax.barh(
        df["country_label"],
        df["deviation"],
        color=colors,
        height=0.72,
    )

    ax.axvline(
        0,
        color=DARK,
        linestyle="--",
        linewidth=1.5,
        label="Parity",
    )

    for bar, value in zip(
        bars,
        df["average_gender_parity_index"],
    ):

        deviation = bar.get_width()

        ax.annotate(
            f"{value:.3f}",
            (
                deviation,
                bar.get_y() + bar.get_height() / 2,
            ),
            xytext=(
                -6 if deviation < 0 else 6,
                0,
            ),
            textcoords="offset points",
            ha=(
                "right"
                if deviation < 0
                else "left"
            ),
            va="center",
            fontsize=8,
        )

    maximum = max(
        0.1,
        float(df["deviation"].abs().max()),
    )

    ax.set_xlim(
        -maximum * 1.30,
        maximum * 1.30,
    )

    ax.set_xlabel(
        "Deviation from parity (index - 1)"
    )

    title(
        ax,
        "Countries Furthest from Gender Parity",
        "Primary enrollment | Negative = below parity",
    )

    ax.legend(
        frameon=False,
    )

    style_axis(ax)

    footer(
        fig,
        "Holy See excluded from comparison: "
        "27 recorded zero values",
    )

    return finish(fig, 9)


# ============================================================
# CHART 10
# ANNUAL INDICATOR EVOLUTION
# ============================================================

def chart_10():

    df = load_analysis(
        10,
        [
            "dataset",
            "indicator_id",
            "year",
            "average_value",
            "observations",
            "valid_observations",
        ],
    )

    df = numeric(
        df,
        [
            "year",
            "average_value",
            "observations",
            "valid_observations",
        ],
    )

    df = df.dropna(
        subset=[
            "year",
            "average_value",
            "valid_observations",
        ]
    )

    require_data(
        df,
        "annual_indicator_evolution",
    )

    indicators = [
        "CR.1",
        "GER.1",
        "GER.1.GPIA",
        "LR.AG15T24",
        "LR.AG15T24.F",
        "XGDP.FSGOV",
    ]

    fig, axes = plt.subplots(
        3,
        2,
        figsize=(16, 14),
    )

    axes = axes.flatten()

    for index, indicator in enumerate(indicators):

        ax = axes[index]

        subset = df[
            df["indicator_id"] == indicator
        ].sort_values("year")

        if subset.empty:
            ax.set_visible(False)
            continue

        color = PALETTE[
            index % len(PALETTE)
        ]

        ax.plot(
            subset["year"],
            subset["average_value"],
            color=color,
            linewidth=2,
            marker="o",
            markersize=3,
        )

        metadata = INDICATORS[indicator]

        ax.set_title(
            f"{metadata['label']} ({indicator})",
            fontsize=11,
            fontweight="bold",
            pad=12,
        )

        ax.set_ylabel(
            metadata["unit"],
            fontsize=9,
        )

        ax.set_xlabel("Year")

        ax.xaxis.set_major_locator(
            MaxNLocator(
                integer=True,
                nbins=6,
            )
        )

        # Compare coverage with the 2024 reference.
        # Highlight years below 50% of that coverage.

        reference = subset[
            subset["year"] == REFERENCE_YEAR
        ]

        if not reference.empty:

            reference_count = float(
                reference.iloc[0][
                    "valid_observations"
                ]
            )

            if reference_count > 0:

                low_coverage = subset[
                    subset["valid_observations"]
                    < reference_count * LOW_COVERAGE_RATIO
                ]

                if not low_coverage.empty:

                    ax.scatter(
                        low_coverage["year"],
                        low_coverage["average_value"],
                        color=RED,
                        s=55,
                        zorder=5,
                        edgecolor="white",
                        linewidth=0.7,
                    )

                    for row in low_coverage.itertuples():

                        ax.annotate(
                            f"n={int(row.valid_observations)}",
                            (
                                row.year,
                                row.average_value,
                            ),
                            xytext=(0, 9),
                            textcoords="offset points",
                            ha="center",
                            fontsize=7,
                            color=RED,
                        )

        style_axis(
            ax,
            "y",
        )

    fig.suptitle(
        "Annual Evolution of Education Indicators",
        fontsize=19,
        fontweight="bold",
        y=0.985,
    )

    fig.text(
        0.5,
        0.957,
        "Indicator-specific averages | 2000-2026",
        ha="center",
        fontsize=11,
        color=MUTED,
    )

    fig.tight_layout(
        rect=[0.02, 0.06, 0.98, 0.91],
        h_pad=3.0,
        w_pad=2.0,
    )

    footer(
        fig,
        "Red points = coverage below 50% of 2024; "
        "changing country samples limit trend comparisons",
    )

    return finish(fig, 10)


# ============================================================
# CHART 11
# COUNTRY COMPARISON
# ============================================================

def chart_11():

    df = prepare_country_ranking(
        11,
        "latest_enrollment_rate",
    )

    df = numeric(
        df,
        ["latest_available_year"],
    )

    labels = []

    for row in df.itertuples():

        year = (
            str(int(row.latest_available_year))
            if pd.notna(row.latest_available_year)
            else "unknown"
        )

        labels.append(
            f"{row.country_label} ({year})"
        )

    fig, ax = figure(
        height=9.5
    )

    horizontal_chart(
        ax,
        labels,
        df["latest_enrollment_rate"],
        SECONDARY,
        decimals=2,
    )

    ax.set_xlabel(
        "Latest available gross enrollment rate (%)"
    )

    title(
        ax,
        "Top 15 Countries by Latest Primary Enrollment",
        "Latest available observation for each country",
    )

    footer(
        fig,
        "Years shown in parentheses; "
        "gross enrollment can exceed 100%",
    )

    return finish(fig, 11)


# ============================================================
# CHART 12
# SDG VS OPRI COMPARISON
# ============================================================

def chart_12():

    df = load_analysis(
        12,
        [
            "dataset",
            "total_observations",
            "valid_observations",
            "missing_observations",
            "completeness_pct",
        ],
    )

    df = numeric(
        df,
        [
            "total_observations",
            "valid_observations",
            "missing_observations",
            "completeness_pct",
        ],
    )

    df = df.sort_values("dataset")

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(15, 7),
    )

    x = np.arange(len(df))

    valid = df[
        "valid_observations"
    ].to_numpy(dtype=float)

    missing = df[
        "missing_observations"
    ].to_numpy(dtype=float)

    totals = valid + missing

    axes[0].bar(
        x,
        valid,
        color=PRIMARY,
        label="Valid",
    )

    axes[0].bar(
        x,
        missing,
        bottom=valid,
        color=RED,
        label="Missing",
    )

    axes[0].set_xticks(x)

    axes[0].set_xticklabels(
        df["dataset"]
    )

    axes[0].set_ylim(
        0,
        max(totals) * 1.15,
    )

    for i, total in enumerate(totals):

        axes[0].text(
            i,
            total + max(totals) * 0.02,
            f"{int(total):,}",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )

    axes[0].set_title(
        "National Observations",
        fontsize=14,
        fontweight="bold",
        pad=20,
    )

    axes[0].set_ylabel(
        "Number of observations"
    )

    axes[0].yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, _: f"{value / 1e6:.1f}M"
        )
    )

    axes[0].legend(
        frameon=False,
    )

    colors = [
        PRIMARY if dataset == "OPRI"
        else SECONDARY
        for dataset in df["dataset"]
    ]

    bars = axes[1].bar(
        df["dataset"],
        df["completeness_pct"],
        color=colors,
    )

    axes[1].set_ylim(0, 108)

    axes[1].set_ylabel(
        "Valid numerical values (%)"
    )

    axes[1].set_title(
        "Data Completeness",
        fontsize=14,
        fontweight="bold",
        pad=20,
    )

    annotate_bars(
        axes[1],
        bars,
        df["completeness_pct"],
        decimals=1,
        suffix="%",
    )

    for ax in axes:
        style_axis(ax, "y")

    fig.suptitle(
        "SDG vs OPRI Dataset Comparison",
        fontsize=19,
        fontweight="bold",
        y=0.985,
    )

    fig.tight_layout(
        rect=[0.02, 0.07, 0.98, 0.91],
        w_pad=3,
    )

    footer(
        fig,
        "National observations, 2000-2026; "
        "completeness measures non-null VALUE fields",
    )

    return finish(fig, 12)


# ============================================================
# CHART 13
# MISSING VALUE ANALYSIS
# ============================================================

def chart_13():

    df = load_analysis(
        13,
        [
            "dataset",
            "indicator_id",
            "total_observations",
            "missing_values",
            "missing_percentage",
        ],
    )

    df = numeric(
        df,
        [
            "total_observations",
            "missing_values",
            "missing_percentage",
        ],
    )

    df = df.dropna(
        subset=[
            "missing_values",
            "missing_percentage",
        ]
    )

    df["label"] = (
        df["dataset"].astype(str)
        + " | "
        + df["indicator_id"].astype(str)
    )

    df = df.sort_values(
        "missing_percentage"
    )

    fig, ax = figure(
        height=8
    )

    bars = ax.barh(
        df["label"],
        df["missing_percentage"],
        color=RED,
        height=0.65,
    )

    maximum = max(
        float(df["missing_percentage"].max()),
        0.01,
    )

    ax.set_xlim(
        0,
        maximum * 1.75,
    )

    for bar, row in zip(
        bars,
        df.itertuples(),
    ):

        annotation = (
            f"{row.missing_percentage:.3f}%"
            f" | {int(row.missing_values):,}"
            f"/{int(row.total_observations):,}"
        )

        ax.annotate(
            annotation,
            (
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2,
            ),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
        )

    ax.set_xlabel(
        "Missing numerical values (%)"
    )

    title(
        ax,
        "Missing Values by Education Indicator",
        "Percentage and exact missing/total observations",
    )

    style_axis(ax)

    footer(
        fig,
        "Missingness measured among recorded observations",
    )

    return finish(fig, 13)


# ============================================================
# CHART 14
# STATISTICAL OUTLIERS
# ============================================================

def chart_14():

    df = load_analysis(
        14,
        [
            "dataset",
            "indicator_id",
            "observed_value",
            "lower_boundary",
            "upper_boundary",
        ],
    )

    df = numeric(
        df,
        [
            "observed_value",
            "lower_boundary",
            "upper_boundary",
        ],
    )

    df = df.dropna(
        subset=[
            "observed_value",
            "lower_boundary",
            "upper_boundary",
        ]
    )

    require_data(
        df,
        "extreme_value_detection",
    )

    df["label"] = (
        df["dataset"].astype(str)
        + " | "
        + df["indicator_id"].astype(str)
    )

    df["direction"] = np.where(
        df["observed_value"] < df["lower_boundary"],
        "Below lower boundary",
        "Above upper boundary",
    )

    summary = (
        df.groupby(
            ["label", "direction"]
        )
        .size()
        .unstack(fill_value=0)
    )

    summary = summary.reindex(
        columns=[
            "Below lower boundary",
            "Above upper boundary",
        ],
        fill_value=0,
    )

    summary["total"] = summary.sum(axis=1)

    summary = summary.sort_values(
        "total"
    )

    fig, ax = figure(
        height=8.5
    )

    y = np.arange(len(summary))

    below = summary[
        "Below lower boundary"
    ].to_numpy()

    above = summary[
        "Above upper boundary"
    ].to_numpy()

    ax.barh(
        y,
        below,
        color=PRIMARY,
        label="Below lower boundary",
    )

    ax.barh(
        y,
        above,
        left=below,
        color=RED,
        label="Above upper boundary",
    )

    ax.set_yticks(y)

    ax.set_yticklabels(
        summary.index
    )

    totals = below + above

    ax.set_xlim(
        0,
        max(totals) * 1.18,
    )

    for i, total in enumerate(totals):

        ax.text(
            total + max(totals) * 0.012,
            i,
            f"{int(total):,}",
            va="center",
            fontsize=9,
            fontweight="bold",
        )

    ax.set_xlabel(
        "Number of IQR outlier observations"
    )

    title(
        ax,
        "Statistical Outliers by Education Indicator",
        "Observations outside 1.5 times the IQR",
    )

    ax.legend(
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(1.0, 1.0),
        ncol=1,
    )

    style_axis(ax)

    footer(
        fig,
        "Outlier counts are not normalized by indicator volume",
    )

    return finish(fig, 14)


# ============================================================
# CHART 15
# COUNTRY EDUCATION RANKING
# ============================================================

def chart_15():

    df = load_analysis(
        15,
        [
            "education_rank",
            "country_id",
            "country_name_en",
            "latest_available_year",
            "primary_completion_rate",
        ],
    )

    df = numeric(
        df,
        [
            "education_rank",
            "latest_available_year",
            "primary_completion_rate",
        ],
    )

    df = country_labels(df)

    df = df.dropna(
        subset=[
            "education_rank",
            "primary_completion_rate",
        ]
    )

    df = (
        df.sort_values(
            [
                "education_rank",
                "country_id",
            ]
        )
        .head(15)
    )

    df = df.sort_values(
        [
            "primary_completion_rate",
            "country_label",
        ]
    )

    labels = []

    for row in df.itertuples():

        year = (
            str(int(row.latest_available_year))
            if pd.notna(row.latest_available_year)
            else "unknown"
        )

        labels.append(
            f"{row.country_label} ({year})"
        )

    fig, ax = figure(
        height=9.5
    )

    horizontal_chart(
        ax,
        labels,
        df["primary_completion_rate"],
        PRIMARY,
        decimals=2,
    )

    ax.set_xlabel(
        "Latest available primary completion rate (%)"
    )

    title(
        ax,
        "Top 15 Countries by Primary Completion",
        "Latest available observations; reference years shown",
    )

    footer(
        fig,
        "Countries may have different reference years; "
        "ties use the SQL ranking",
    )

    return finish(fig, 15)


# ============================================================
# 9. CHART REGISTRY
# ============================================================

CHART_FUNCTIONS = {
    1: chart_01,
    2: chart_02,
    3: chart_03,
    4: chart_04,
    5: chart_05,
    6: chart_06,
    7: chart_07,
    8: chart_08,
    9: chart_09,
    10: chart_10,
    11: chart_11,
    12: chart_12,
    13: chart_13,
    14: chart_14,
    15: chart_15,
}


# ============================================================
# 10. GENERATE ONE CHART
# ============================================================

def generate_chart(number):

    if number not in CHART_FUNCTIONS:
        raise ValueError(
            f"Unknown chart number: {number}"
        )

    name = CHART_NAMES[number]

    LOGGER.info("-" * 70)

    LOGGER.info(
        "Generating chart %02d: %s",
        number,
        name,
    )

    start = time.perf_counter()

    try:

        output_path = CHART_FUNCTIONS[number]()

        duration = (
            time.perf_counter() - start
        )

        size_kb = (
            output_path.stat().st_size / 1024
        )

        LOGGER.info(
            "Chart %02d completed | %.2fs | %.2f KB",
            number,
            duration,
            size_kb,
        )

        return {
            "chart_number": number,
            "chart_name": name,
            "status": "SUCCESS",
            "duration_seconds": round(
                duration,
                4,
            ),
            "file_size_kb": round(
                size_kb,
                2,
            ),
            "output_file": output_path.name,
            "generated_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
        }

    finally:
        plt.close("all")


# ============================================================
# 11. GENERATE REPORTS
# ============================================================

def generate_reports(results, total_duration):

    report = pd.DataFrame(results)

    report = report.sort_values(
        "chart_number"
    )

    report.to_csv(
        REPORT_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    successful = int(
        (report["status"] == "SUCCESS").sum()
    )

    total_size = float(
        report["file_size_kb"].sum()
    )

    lines = [
        "=" * 75,
        "GLOBAL EDUCATION ANALYTICS",
        "UNESCO UIS - VISUALIZATION SUMMARY",
        "=" * 75,
        "",
        f"Charts generated: {successful}",
        f"Total duration: {total_duration:.2f} seconds",
        f"Total PNG size: {total_size:.2f} KB",
        f"Resolution: {DPI} DPI",
        f"Output directory: {CHARTS_DIR}",
        "",
        "CHART DETAILS",
        "-" * 75,
    ]

    for _, row in report.iterrows():

        lines.append(
            f"{int(row['chart_number']):02d} | "
            f"{row['chart_name']} | "
            f"{row['status']} | "
            f"{row['file_size_kb']:.2f} KB"
        )

    lines.extend([
        "",
        "DATA QUALITY NOTES",
        "-" * 75,
        "All charts use PostgreSQL analysis CSV exports.",
        "No missing values are invented.",
        "Historical averages are not current-year estimates.",
        "Some country rankings use different reference years.",
        "Statistical outliers are not necessarily errors.",
        "Gross enrollment rates may exceed 100%.",
        "Zimbabwe's single observation is disclosed.",
        "Holy See is excluded only from the parity comparison.",
        "Low annual coverage is highlighted where detectable.",
        "",
        "VISUALIZATION GENERATION COMPLETED SUCCESSFULLY",
        "=" * 75,
    ])

    SUMMARY_FILE.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    LOGGER.info(
        "Visualization report saved: %s",
        REPORT_FILE,
    )

    LOGGER.info(
        "Visualization summary saved: %s",
        SUMMARY_FILE,
    )


# ============================================================
# 12. COMMAND-LINE ARGUMENTS
# ============================================================

def parse_arguments():

    parser = argparse.ArgumentParser(
        description=(
            "Global Education Analytics - "
            "UNESCO UIS Visualization Pipeline"
        )
    )

    parser.add_argument(
        "--chart",
        type=int,
        choices=range(1, EXPECTED_CHARTS + 1),
        metavar="N",
        help="Generate one chart (1-15)",
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="List available charts",
    )

    return parser.parse_args()


# ============================================================
# 13. LIST CHARTS
# ============================================================

def list_charts():

    print("=" * 75)
    print("GLOBAL EDUCATION ANALYTICS")
    print("AVAILABLE VISUALIZATIONS")
    print("=" * 75)

    for number, name in CHART_NAMES.items():
        print(f"{number:02d}. {name}")

    print("=" * 75)


# ============================================================
# 14. MAIN PIPELINE
# ============================================================

def main():

    args = parse_arguments()

    if args.list:
        list_charts()
        return 0

    configure_style()

    start = time.perf_counter()

    LOGGER.info("=" * 75)
    LOGGER.info("GLOBAL EDUCATION ANALYTICS")
    LOGGER.info("UNESCO UIS - VISUALIZATION PIPELINE")
    LOGGER.info("=" * 75)

    try:

        if args.chart is not None:
            selected = [args.chart]
        else:
            selected = list(CHART_FUNCTIONS.keys())

        LOGGER.info(
            "Selected charts: %s",
            len(selected),
        )

        results = []

        for number in selected:

            result = generate_chart(number)

            results.append(result)

        duration = time.perf_counter() - start

        if len(results) != len(selected):
            raise ValueError(
                "Not all selected charts were generated"
            )

        generate_reports(
            results,
            duration,
        )

        LOGGER.info("=" * 75)

        LOGGER.info(
            "VISUALIZATION PIPELINE COMPLETED SUCCESSFULLY"
        )

        LOGGER.info(
            "Charts generated: %s/%s",
            len(results),
            len(selected),
        )

        LOGGER.info(
            "Total duration: %.2f seconds",
            duration,
        )

        LOGGER.info(
            "Output directory: %s",
            CHARTS_DIR,
        )

        LOGGER.info("=" * 75)

        return 0

    except Exception:

        LOGGER.exception(
            "Visualization pipeline failed"
        )

        return 1

    finally:
        plt.close("all")


# ============================================================
# 15. ENTRY POINT
# ============================================================

if __name__ == "__main__":
    sys.exit(main())


# ============================================================
# END OF FILE
# ============================================================