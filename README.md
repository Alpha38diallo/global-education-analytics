# 🌍 Global Education Analytics

### UNESCO UIS | Data Engineering & Data Analytics

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Processing-150458)
![SQL](https://img.shields.io/badge/SQL-Data%20Analysis-orange)
![Status](https://img.shields.io/badge/Status-Completed-brightgreen)

## 📌 Project Overview

**Global Education Analytics** is an end-to-end Data Engineering and Data Analytics project based on official education datasets from the **UNESCO Institute for Statistics (UIS)**.

The project implements a complete ETL pipeline to extract, transform, validate, and load large-scale education data into PostgreSQL.

It then uses SQL, Python, Pandas, Matplotlib, and Seaborn to explore international education indicators and generate professional visualizations.

### Key Project Metrics

| Metric | Result |
|---|---:|
| Data provider | UNESCO UIS |
| Datasets | SDG and OPRI |
| Data release | November 2026 |
| Total PostgreSQL records | 14,442,748 |
| PostgreSQL tables | 12 |
| SQL analyses | 15 |
| Generated visualizations | 15 |
| Featured visualizations | 6 |
| Main analysis period | 2000–2026 |
| Raw data volume | Approximately 1.05 GiB |

> The total record count includes national data, regional data, metadata, and reference tables. It does not represent 14.4 million unique country-year observations.

---

## 🎯 Project Objectives

The main objectives are to:

1. Build a reproducible ETL pipeline using Python.
2. Process large UNESCO datasets efficiently.
3. Clean and validate education data.
4. Store structured datasets in PostgreSQL.
5. Perform SQL-based statistical analyses.
6. Compare international education indicators.
7. Investigate historical education trends.
8. Identify missing values and statistical outliers.
9. Generate professional visualizations.
10. Demonstrate practical Data Engineering skills.

---

## 📚 Data Sources

### UNESCO Institute for Statistics

**Official data provider:** UNESCO Institute for Statistics (UIS)

- Official website: https://uis.unesco.org/
- Data Browser: https://databrowser.uis.unesco.org/
- Data release: November 2026

### Datasets Used

**1. SDG — Sustainable Development Goals**

Contains education indicators related to international sustainable development monitoring.

**2. OPRI — UNESCO UIS Education Indicators**

Contains additional education indicators used for international education analysis.

Both datasets include:

- Country-level observations
- Regional observations
- Country reference tables
- Regional reference tables
- Indicator descriptions
- Statistical metadata

### Dataset Volume

| Dataset | Records | Tables |
|---|---:|---:|
| SDG | 4,030,629 | 6 |
| OPRI | 10,412,119 | 6 |
| **Total** | **14,442,748** | **12** |

### Data Attribution

> **Source:** UNESCO Institute for Statistics (UIS), SDG and OPRI datasets, November 2026 release.

This is an independent educational and analytical project. It is not an official UNESCO publication.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | ETL development and automation |
| Pandas | Data extraction and transformation |
| NumPy | Numerical processing |
| PostgreSQL | Relational database |
| SQL | Statistical and analytical queries |
| Psycopg2 | PostgreSQL connectivity |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| Git | Version control |
| GitHub | Portfolio publication |

---

## 🏗️ Project Architecture

```text
global-education-analytics/
│
├── data/
│   ├── raw/
│   │   ├── SDG/
│   │   └── OPRI/
│   │
│   └── processed/
│       ├── SDG/
│       ├── OPRI/
│       ├── analysis/
│       └── reports/
│
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   ├── analysis.py
│   └── visualization.py
│
├── sql/
│   ├── schema.sql
│   ├── queries.sql
│   └── queries_results.txt
│
├── dashboard/
│   └── charts/
│
├── tests/
│
├── docs/
│
├── logs/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 🔄 ETL Pipeline

The project implements an Extract, Transform, Load (ETL) architecture.

### 1. Extract

**Script:** `src/extract.py`

The extraction pipeline:

- Reads UNESCO CSV files.
- Validates source file structures.
- Processes large datasets in chunks.
- Standardizes column names.
- Preserves dataset provenance.
- Exports extracted records.
- Generates extraction reports.

Large CSV files are processed in batches to reduce memory consumption.

### 2. Transform

**Script:** `src/transform.py`

The transformation pipeline:

- Validates data types.
- Standardizes column structures.
- Converts numerical values.
- Validates year fields.
- Preserves missing observations.
- Checks data consistency.
- Generates cleaned datasets.
- Produces transformation reports.

Missing numerical values are preserved rather than replaced with fabricated values.

### 3. Load

**Script:** `src/load.py`

The loading pipeline:

- Connects to PostgreSQL.
- Validates destination tables.
- Imports cleaned CSV files.
- Processes data in batches.
- Preserves SQL NULL values.
- Verifies imported record counts.
- Generates loading reports.

### PostgreSQL Loading Results

| Dataset | Loaded Records | Status |
|---|---:|---|
| SDG | 4,030,629 | Completed |
| OPRI | 10,412,119 | Completed |
| **Total** | **14,442,748** | **Completed** |

All expected records were successfully loaded and verified using PostgreSQL row counts.

---

## 🗄️ PostgreSQL Database

**Database:** `global_education_analytics`

Two schemas are used:

- `sdg`
- `opri`

Each schema contains six tables.

| Table | Description |
|---|---|
| `country` | Country identifiers and names |
| `label` | Education indicator descriptions |
| `region` | Regional reference information |
| `data_national` | Country-level education observations |
| `data_regional` | Regional education observations |
| `metadata` | Additional statistical metadata |

Separating SDG and OPRI preserves the provenance of the original datasets.

---

## 📊 SQL Data Analysis

The project includes **15 SQL analyses**.

| # | Analysis |
|---|---|
| 01 | Dataset Observation Counts |
| 02 | Temporal Coverage |
| 03 | Country Coverage |
| 04 | Primary Completion Rate |
| 05 | Youth Literacy Rate |
| 06 | Female Youth Literacy Rate |
| 07 | Government Education Expenditure |
| 08 | Primary Enrollment Rate |
| 09 | Gender Parity Index |
| 10 | Annual Education Indicator Evolution |
| 11 | Country Comparison |
| 12 | SDG vs OPRI Comparison |
| 13 | Missing Values Analysis |
| 14 | Statistical Outlier Detection |
| 15 | Country Education Ranking |

### Main Education Indicators

| Indicator | Description | Dataset |
|---|---|---|
| `CR.1` | Primary completion rate | SDG |
| `LR.AG15T24` | Youth literacy rate | SDG |
| `LR.AG15T24.F` | Female youth literacy rate | SDG |
| `XGDP.FSGOV` | Government education expenditure (% GDP) | SDG |
| `GER.1` | Gross enrollment ratio in primary education | OPRI |
| `GER.1.GPIA` | Gender parity index | OPRI |

The main analytical period is **2000–2026**.

Historical observations are retained for supplementary analyses.

---

# 📈 Data Visualizations

The project generates **15 professional PNG visualizations**.

The following six charts highlight the main analytical findings.

## 1. Dataset Observation Counts

![Dataset Observation Counts](dashboard/charts/01_dataset_observation_counts.png)

This visualization compares the number of national and regional observations in the SDG and OPRI datasets.

### Key Findings

- OPRI contains approximately 7.45 million national and regional observations.
- SDG contains approximately 2.28 million national and regional observations.
- Together, they provide approximately 9.74 million national and regional observations.

These figures exclude metadata and reference tables.

---

## 2. Temporal Coverage of Education Indicators

![Temporal Coverage](dashboard/charts/02_temporal_coverage.png)

This visualization presents the first and last available years for six major education indicators.

### Key Findings

- Most selected indicators have historical observations beginning in 1970.
- Primary completion observations begin in 1990.
- Several indicators contain observations through 2026.
- Youth literacy indicators extend through 2025.

**Important:** The first and last available years do not imply continuous annual coverage.

---

## 3. Primary Education Completion

![Primary Completion Rate](dashboard/charts/04_primary_completion_rate.png)

This visualization compares primary completion rates across countries.

### Key Findings

- Several countries report completion rates near 100%.
- The number of available observations differs between countries.
- Countries with very limited observations require cautious interpretation.

A high completion rate based on one observation should not be interpreted as equally robust as a rate supported by a longer time series.

---

## 4. Government Education Expenditure

![Government Education Expenditure](dashboard/charts/07_public_education_expenditure.png)

This visualization examines government expenditure on education as a percentage of GDP.

### Key Findings

- Education expenditure varies considerably between countries.
- Zimbabwe records an unusually high observation of approximately 60.43% in 2020.
- This value is based on a single observation in the selected analysis.
- Extreme observations require additional contextual verification.

Statistical outliers are retained rather than automatically removed.

---

## 5. Gender Parity in Primary Education

![Gender Parity Index](dashboard/charts/09_gender_parity_index.png)

This visualization explores gender parity in primary education.

### Key Findings

The Gender Parity Index (GPI) provides information about differences between female and male enrollment.

- GPI = 1 indicates parity.
- GPI < 1 indicates a lower female-to-male ratio.
- GPI > 1 indicates a higher female-to-male ratio.

Gender parity provides an important complementary perspective to overall enrollment rates.

---

## 6. Country Education Ranking

![Country Education Ranking](dashboard/charts/15_country_education_ranking.png)

This visualization ranks countries using their latest available primary completion observations.

### Key Findings

Several countries report completion rates of 100%, including:

- Sweden
- Republic of Korea
- Qatar
- Norway
- Finland
- Denmark

However, the reference years differ.

For example:

| Country | Reference Year | Completion Rate |
|---|---:|---:|
| Sweden | 2023 | 100.00% |
| Republic of Korea | 2012 | 100.00% |
| Qatar | 2023 | 100.00% |
| Norway | 2023 | 100.00% |
| Finland | 2023 | 100.00% |
| Denmark | 2023 | 100.00% |

The ranking therefore compares the latest available observations rather than results from a single common year.

---

## 🔍 Key Analytical Findings

### 1. International Education Coverage

The UNESCO datasets provide extensive international coverage.

However, data availability varies across countries, indicators, and years.

### 2. Primary Education Completion

Several countries report completion rates near 100%.

These results must be interpreted alongside their reference years and observation counts.

### 3. Government Education Expenditure

Education expenditure differs substantially between countries.

Some observations are statistically extreme and require careful interpretation.

### 4. Gender Parity

Gender parity indicators help identify differences between female and male enrollment.

They complement traditional education access indicators.

### 5. Statistical Outliers

The project uses the Interquartile Range (IQR) method to identify unusual observations.

The standard IQR rule identifies observations outside:

- Lower boundary: Q1 - 1.5 × IQR
- Upper boundary: Q3 + 1.5 × IQR

These observations are not automatically considered invalid.

### 6. Data Completeness

Missing values and uneven temporal coverage affect international comparisons.

The project explicitly identifies these limitations rather than hiding them.

---

## ⚠️ Analytical Limitations

The following limitations should be considered:

1. Education indicators have different historical coverage.
2. Some countries have relatively few observations.
3. Missing values affect statistical comparisons.
4. Annual averages may involve changing groups of countries.
5. Country rankings may combine different reference years.
6. Extreme values do not necessarily indicate data errors.
7. Statistical associations do not establish causality.
8. The results describe the selected UNESCO datasets and analysis methods.

---

## 🚀 Installation and Usage

### 1. Clone the Repository

```bash
git clone <repository-url>
cd global-education-analytics
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Prepare PostgreSQL

Create the database:

```bash
createdb global_education_analytics
```

Create the database schemas and tables:

```bash
psql -d global_education_analytics -f sql/schema.sql
```

### 5. Download UNESCO Data

Download the SDG and OPRI datasets from the official UNESCO UIS Data Browser:

https://databrowser.uis.unesco.org/

Place the original CSV files in:

```text
data/raw/SDG/
data/raw/OPRI/
```

### 6. Run the ETL Pipeline

Validate the configuration:

```bash
python src/config.py
```

Extract the data:

```bash
python src/extract.py
```

Transform the data:

```bash
python src/transform.py
```

Load the data into PostgreSQLn src/analysis.py
```

### 9. Generate Visualizations

```bash
python src/visualization.py
```

The generated charts are saved in:

```text
dashboard/charts/
```

---

## 🔐 Data Management

Large raw and processed datasets are excluded from Git tracking.

The `.gitignore` file includes:

```gitignore
data/raw/
data/processed/
venv/
.env
logs/
```

This prevents accidental publication of large datasets, temporary files, and local credentials.

The visualization images remain available for GitHub publication.

---

## 📚 References

### Primary Data Source

**UNESCO Institute for Statistics (UIS)**

- Official website: https://uis.unesco.org/
- Data Browser: https://databrowser.uis.unesco.org/
- Dataset release: November 2026
- Datasets: SDG and OPRI

### Attribution

> Data source: UNESCO Institute for Statistics (UIS), SDG and OPRI datasets, November 2026 release.

> Analysis, ETL pipeline, SQL queries, and visualizations developed independently for the Global Education Analytics project.

---

## 💡 Skills Demonstrated

### Data Engineering

- ETL pipeline development
- Batch data processing
- Data transformation
- Data validation
- PostgreSQL database integration
- Relational database modeling
- Error handling and logging

### Data Analytics

- SQL analytical queries
- Statistical comparisons
- International education analysis
- Missing value analysis
- Outlier detection
- Data visualization

### Software Engineering

- Modular Python development
- Reproducible workflows
- Git version control
- Technical documentation

---

## 👨‍💻 Author

**Alpha Diallo**

Data Analyst | Developer | Aspiring Data Engineer

Building practical Data Engineering and Data Analytics projects using Python, SQL, PostgreSQL, and real-world datasets.

---

## 📜 License and Data Usage

This project is developed for educational and portfolio purposes.

The underlying education datasets belong to their respective data providers.

Users should consult the UNESCO Institute for Statistics for applicable data access, attribution, and reuse conditions.

---

⭐ If you find this project useful, consider starring the repository!