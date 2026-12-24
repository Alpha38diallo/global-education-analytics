-- ============================================================
-- GLOBAL EDUCATION ANALYTICS
-- UNESCO UIS - SQL DATA ANALYSIS
-- ============================================================
--
-- File: sql/queries.sql
-- Database: global_education_analytics
-- PostgreSQL: 16+
--
-- Source:
-- UNESCO Institute for Statistics (UIS)
-- Release: November 2026
--
-- Datasets:
-- 1. SDG
-- 2. OPRI
--
-- Main analysis period:
-- 2000 - 2026
--
-- Total analyses: 15
--
-- IMPORTANT:
-- - All queries are read-only.
-- - No tables are modified.
-- - Missing numerical values are excluded from averages.
-- - Historical observations remain available.
-- - SDG and OPRI are analyzed separately when necessary.
-- - Country identifiers are preserved.
-- - No missing values are invented.
--
-- ============================================================


-- ============================================================
-- QUERY 01
-- DATASET OBSERVATION COUNTS
-- ============================================================
--
-- Objective:
-- Compare the volume of national and regional observations
-- between SDG and OPRI.
--
-- ============================================================

SELECT
    dataset,
    SUM(national_observations) AS national_observations,
    SUM(regional_observations) AS regional_observations,
    SUM(national_observations + regional_observations)
        AS total_observations

FROM (
    SELECT
        'SDG' AS dataset,
        COUNT(*) AS national_observations,
        0::BIGINT AS regional_observations
    FROM sdg.data_national

    UNION ALL

    SELECT
        'SDG',
        0::BIGINT,
        COUNT(*)
    FROM sdg.data_regional

    UNION ALL

    SELECT
        'OPRI',
        COUNT(*),
        0::BIGINT
    FROM opri.data_national

    UNION ALL

    SELECT
        'OPRI',
        0::BIGINT,
        COUNT(*)
    FROM opri.data_regional
) AS dataset_counts

GROUP BY dataset
ORDER BY dataset;


-- ============================================================
-- QUERY 02
-- TEMPORAL COVERAGE OF EDUCATION INDICATORS
-- ============================================================
--
-- Objective:
-- Identify the available years and observation counts
-- for each selected education indicator.
--
-- ============================================================

SELECT
    dataset,
    indicator_id,
    COUNT(*) AS total_observations,
    COUNT(value) AS valid_observations,
    COUNT(DISTINCT country_id) AS countries,
    MIN(year) AS first_year,
    MAX(year) AS last_year

FROM (
    SELECT
        'SDG' AS dataset,
        indicator_id,
        country_id,
        year,
        value
    FROM sdg.data_national
    WHERE indicator_id IN (
        'CR.1',
        'LR.AG15T24',
        'LR.AG15T24.F',
        'XGDP.FSGOV'
    )

    UNION ALL

    SELECT
        'OPRI',
        indicator_id,
        country_id,
        year,
        value
    FROM opri.data_national
    WHERE indicator_id IN (
        'GER.1',
        'GER.1.GPIA'
    )
) AS education_data

GROUP BY
    dataset,
    indicator_id

ORDER BY
    dataset,
    indicator_id;


-- ============================================================
-- QUERY 03
-- COUNTRY COVERAGE BY EDUCATION INDICATOR
-- ============================================================
--
-- Objective:
-- Measure geographical coverage between 2000 and 2026.
--
-- ============================================================

SELECT
    dataset,
    indicator_id,
    COUNT(DISTINCT country_id) AS countries_covered,
    COUNT(*) AS total_observations,
    COUNT(value) AS valid_observations,

    ROUND(
        100.0 * COUNT(value)
        / NULLIF(COUNT(*), 0),
        2
    ) AS data_completeness_pct

FROM (
    SELECT
        'SDG' AS dataset,
        indicator_id,
        country_id,
        year,
        value
    FROM sdg.data_national

    WHERE indicator_id IN (
        'CR.1',
        'LR.AG15T24',
        'LR.AG15T24.F',
        'XGDP.FSGOV'
    )

    UNION ALL

    SELECT
        'OPRI',
        indicator_id,
        country_id,
        year,
        value
    FROM opri.data_national

    WHERE indicator_id IN (
        'GER.1',
        'GER.1.GPIA'
    )
) AS education_data

WHERE year BETWEEN 2000 AND 2026

GROUP BY
    dataset,
    indicator_id

ORDER BY
    countries_covered DESC,
    dataset,
    indicator_id;


-- ============================================================
-- QUERY 04
-- PRIMARY EDUCATION COMPLETION RATE
-- ============================================================
--
-- Indicator:
-- CR.1
--
-- Objective:
-- Analyze primary education completion rates by country.
--
-- ============================================================

SELECT
    d.country_id,
    c.country_name_en,
    COUNT(*) AS observations,
    MIN(d.year) AS first_year,
    MAX(d.year) AS last_year,

    ROUND(
        AVG(d.value)::NUMERIC,
        2
    ) AS average_completion_rate,

    ROUND(
        MIN(d.value)::NUMERIC,
        2
    ) AS minimum_completion_rate,

    ROUND(
        MAX(d.value)::NUMERIC,
        2
    ) AS maximum_completion_rate

FROM sdg.data_national AS d

LEFT JOIN sdg.country AS c
    ON d.country_id = c.country_id

WHERE
    d.indicator_id = 'CR.1'
    AND d.year BETWEEN 2000 AND 2026
    AND d.value IS NOT NULL

GROUP BY
    d.country_id,
    c.country_name_en

ORDER BY
    average_completion_rate DESC,
    d.country_id;


-- ============================================================
-- QUERY 05
-- YOUTH LITERACY RATE
-- ============================================================
--
-- Indicator:
-- LR.AG15T24
--
-- Objective:
-- Analyze literacy rates among young people aged 15-24.
--
-- ============================================================

SELECT
    d.country_id,
    c.country_name_en,
    COUNT(*) AS observations,

    ROUND(
        AVG(d.value)::NUMERIC,
        2
    ) AS average_youth_literacy_rate,

    MIN(d.year) AS first_year,
    MAX(d.year) AS last_year

FROM sdg.data_national AS d

LEFT JOIN sdg.country AS c
    ON d.country_id = c.country_id

WHERE
    d.indicator_id = 'LR.AG15T24'
    AND d.year BETWEEN 2000 AND 2026
    AND d.value IS NOT NULL

GROUP BY
    d.country_id,
    c.country_name_en

ORDER BY
    average_youth_literacy_rate DESC,
    d.country_id;


-- ============================================================
-- QUERY 06
-- FEMALE YOUTH LITERACY RATE
-- ============================================================
--
-- Indicator:
-- LR.AG15T24.F
--
-- Objective:
-- Analyze literacy rates among young women aged 15-24.
--
-- ============================================================

SELECT
    d.country_id,
    c.country_name_en,
    COUNT(*) AS observations,

    ROUND(
        AVG(d.value)::NUMERIC,
        2
    ) AS average_female_literacy_rate,

    MIN(d.year) AS first_year,
    MAX(d.year) AS last_year

FROM sdg.data_national AS d

LEFT JOIN sdg.country AS c
    ON d.country_id = c.country_id

WHERE
    d.indicator_id = 'LR.AG15T24.F'
    AND d.year BETWEEN 2000 AND 2026
    AND d.value IS NOT NULL

GROUP BY
    d.country_id,
    c.country_name_en

ORDER BY
    average_female_literacy_rate DESC,
    d.country_id;


-- ============================================================
-- QUERY 07
-- PUBLIC EDUCATION EXPENDITURE
-- ============================================================
--
-- Indicator:
-- XGDP.FSGOV
--
-- Objective:
-- Analyze public education expenditure as a percentage
-- of GDP.
--
-- ============================================================

SELECT
    d.country_id,
    c.country_name_en,
    COUNT(*) AS observations,

    ROUND(
        AVG(d.value)::NUMERIC,
        2
    ) AS average_education_expenditure_pct,

    ROUND(
        MIN(d.value)::NUMERIC,
        2
    ) AS minimum_expenditure_pct,

    ROUND(
        MAX(d.value)::NUMERIC,
        2
    ) AS maximum_expenditure_pct

FROM sdg.data_national AS d

LEFT JOIN sdg.country AS c
    ON d.country_id = c.country_id

WHERE
    d.indicator_id = 'XGDP.FSGOV'
    AND d.year BETWEEN 2000 AND 2026
    AND d.value IS NOT NULL

GROUP BY
    d.country_id,
    c.country_name_en

ORDER BY
    average_education_expenditure_pct DESC,
    d.country_id;


-- ============================================================
-- QUERY 08
-- PRIMARY SCHOOL GROSS ENROLLMENT RATE
-- ============================================================
--
-- Indicator:
-- GER.1
--
-- Objective:
-- Analyze primary education gross enrollment rates.
--
-- ============================================================

SELECT
    d.country_id,
    c.country_name_en,
    COUNT(*) AS observations,

    ROUND(
        AVG(d.value)::NUMERIC,
        2
    ) AS average_enrollment_rate,

    ROUND(
        MIN(d.value)::NUMERIC,
        2
    ) AS minimum_enrollment_rate,

    ROUND(
        MAX(d.value)::NUMERIC,
        2
    ) AS maximum_enrollment_rate

FROM opri.data_national AS d

LEFT JOIN opri.country AS c
    ON d.country_id = c.country_id

WHERE
    d.indicator_id = 'GER.1'
    AND d.year BETWEEN 2000 AND 2026
    AND d.value IS NOT NULL

GROUP BY
    d.country_id,
    c.country_name_en

ORDER BY
    average_enrollment_rate DESC,
    d.country_id;


-- ============================================================
-- QUERY 09
-- GENDER PARITY IN PRIMARY EDUCATION
-- ============================================================
--
-- Indicator:
-- GER.1.GPIA
--
-- Objective:
-- Analyze gender parity in primary education.
--
-- Interpretation:
-- Values close to 1 indicate parity.
-- Values below 1 indicate lower female enrollment.
-- Values above 1 indicate higher female enrollment.
--
-- ============================================================

SELECT
    d.country_id,
    c.country_name_en,
    COUNT(*) AS observations,

    ROUND(
        AVG(d.value)::NUMERIC,
        4
    ) AS average_gender_parity_index,

    ROUND(
        ABS(AVG(d.value) - 1)::NUMERIC,
        4
    ) AS distance_from_parity

FROM opri.data_national AS d

LEFT JOIN opri.country AS c
    ON d.country_id = c.country_id

WHERE
    d.indicator_id = 'GER.1.GPIA'
    AND d.year BETWEEN 2000 AND 2026
    AND d.value IS NOT NULL

GROUP BY
    d.country_id,
    c.country_name_en

ORDER BY
    distance_from_parity ASC,
    d.country_id;


-- ============================================================
-- QUERY 10
-- ANNUAL EVOLUTION OF EDUCATION INDICATORS
-- ============================================================
--
-- Objective:
-- Calculate annual average indicator values.
--
-- Note:
-- Averages are calculated separately for each indicator.
-- Indicators with different units are never combined.
--
-- ============================================================

SELECT
    dataset,
    indicator_id,
    year,
    COUNT(*) AS observations,
    COUNT(value) AS valid_observations,

    ROUND(
        AVG(value)::NUMERIC,
        4
    ) AS average_value

FROM (
    SELECT
        'SDG' AS dataset,
        indicator_id,
        year,
        value
    FROM sdg.data_national

    WHERE indicator_id IN (
        'CR.1',
        'LR.AG15T24',
        'LR.AG15T24.F',
        'XGDP.FSGOV'
    )

    UNION ALL

    SELECT
        'OPRI',
        indicator_id,
        year,
        value
    FROM opri.data_national

    WHERE indicator_id IN (
        'GER.1',
        'GER.1.GPIA'
    )
) AS education_data

WHERE year BETWEEN 2000 AND 2026

GROUP BY
    dataset,
    indicator_id,
    year

ORDER BY
    dataset,
    indicator_id,
    year;


-- ============================================================
-- QUERY 11
-- COUNTRY COMPARISON
-- ============================================================
--
-- Objective:
-- Compare countries using their latest available
-- primary enrollment rate.
--
-- Indicator:
-- GER.1
--
-- ============================================================

WITH ranked_observations AS (

    SELECT
        d.country_id,
        c.country_name_en,
        d.year,
        d.value,

        ROW_NUMBER() OVER (
            PARTITION BY d.country_id
            ORDER BY d.year DESC, d.value DESC
        ) AS row_number

    FROM opri.data_national AS d

    LEFT JOIN opri.country AS c
        ON d.country_id = c.country_id

    WHERE
        d.indicator_id = 'GER.1'
        AND d.year BETWEEN 2000 AND 2026
        AND d.value IS NOT NULL
)

SELECT
    country_id,
    country_name_en,
    year AS latest_available_year,

    ROUND(
        value::NUMERIC,
        2
    ) AS latest_enrollment_rate

FROM ranked_observations

WHERE row_number = 1

ORDER BY
    latest_enrollment_rate DESC,
    country_id;


-- ============================================================
-- QUERY 12
-- SDG VS OPRI DATASET COMPARISON
-- ============================================================
--
-- Objective:
-- Compare dataset coverage and data availability.
--
-- Important:
-- This query compares coverage, not indicator values.
-- Different indicators may use different units.
--
-- ============================================================

SELECT
    dataset,
    COUNT(*) AS total_observations,
    COUNT(value) AS valid_observations,

    COUNT(*) - COUNT(value)
        AS missing_observations,

    COUNT(DISTINCT indicator_id)
        AS total_indicators,

    COUNT(DISTINCT country_id)
        AS total_countries,

    MIN(year) AS first_year,
    MAX(year) AS last_year,

    ROUND(
        100.0 * COUNT(value)
        / NULLIF(COUNT(*), 0),
        2
    ) AS completeness_pct

FROM (
    SELECT
        'SDG' AS dataset,
        indicator_id,
        country_id,
        year,
        value
    FROM sdg.data_national

    WHERE year BETWEEN 2000 AND 2026

    UNION ALL

    SELECT
        'OPRI',
        indicator_id,
        country_id,
        year,
        value
    FROM opri.data_national

    WHERE year BETWEEN 2000 AND 2026
) AS education_data

GROUP BY dataset
ORDER BY dataset;


-- ============================================================
-- QUERY 13
-- MISSING VALUE ANALYSIS
-- ============================================================
--
-- Objective:
-- Identify missing numerical values by dataset
-- and indicator.
--
-- ============================================================

SELECT
    dataset,
    indicator_id,
    COUNT(*) AS total_observations,

    COUNT(value) AS valid_values,

    COUNT(*) - COUNT(value)
        AS missing_values,

    ROUND(
        100.0 * (
            COUNT(*) - COUNT(value)
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS missing_percentage

FROM (
    SELECT
        'SDG' AS dataset,
        indicator_id,
        year,
        value
    FROM sdg.data_national

    WHERE indicator_id IN (
        'CR.1',
        'LR.AG15T24',
        'LR.AG15T24.F',
        'XGDP.FSGOV'
    )

    UNION ALL

    SELECT
        'OPRI',
        indicator_id,
        year,
        value
    FROM opri.data_national

    WHERE indicator_id IN (
        'GER.1',
        'GER.1.GPIA'
    )
) AS education_data

WHERE year BETWEEN 2000 AND 2026

GROUP BY
    dataset,
    indicator_id

ORDER BY
    missing_percentage DESC,
    dataset,
    indicator_id;


-- ============================================================
-- QUERY 14
-- EXTREME VALUE DETECTION
-- ============================================================
--
-- Objective:
-- Identify statistical outliers using the IQR method.
--
-- IQR = Q3 - Q1
--
-- Lower boundary:
-- Q1 - 1.5 * IQR
--
-- Upper boundary:
-- Q3 + 1.5 * IQR
--
-- Important:
-- Statistical outliers are not automatically errors.
--
-- ============================================================

WITH education_data AS (

    SELECT
        'SDG' AS dataset,
        indicator_id,
        country_id,
        year,
        value
    FROM sdg.data_national

    WHERE
        indicator_id IN (
            'CR.1',
            'LR.AG15T24',
            'LR.AG15T24.F',
            'XGDP.FSGOV'
        )
        AND year BETWEEN 2000 AND 2026
        AND value IS NOT NULL

    UNION ALL

    SELECT
        'OPRI',
        indicator_id,
        country_id,
        year,
        value
    FROM opri.data_national

    WHERE
        indicator_id IN (
            'GER.1',
            'GER.1.GPIA'
        )
        AND year BETWEEN 2000 AND 2026
        AND value IS NOT NULL
),

quartiles AS (

    SELECT
        dataset,
        indicator_id,

        PERCENTILE_CONT(0.25)
            WITHIN GROUP (ORDER BY value) AS q1,

        PERCENTILE_CONT(0.75)
            WITHIN GROUP (ORDER BY value) AS q3

    FROM education_data

    GROUP BY
        dataset,
        indicator_id
)

SELECT
    e.dataset,
    e.indicator_id,
    e.country_id,
    e.year,

    ROUND(
        e.value::NUMERIC,
        4
    ) AS observed_value,

    ROUND(
        (q.q1 - 1.5 * (q.q3 - q.q1))::NUMERIC,
        4
    ) AS lower_boundary,

    ROUND(
        (q.q3 + 1.5 * (q.q3 - q.q1))::NUMERIC,
        4
    ) AS upper_boundary

FROM education_data AS e

INNER JOIN quartiles AS q
    ON e.dataset = q.dataset
    AND e.indicator_id = q.indicator_id

WHERE
    e.value < q.q1 - 1.5 * (q.q3 - q.q1)
    OR
    e.value > q.q3 + 1.5 * (q.q3 - q.q1)

ORDER BY
    e.dataset,
    e.indicator_id,
    e.year DESC,
    e.country_id;


-- ============================================================
-- QUERY 15
-- COUNTRY EDUCATION RANKING
-- ============================================================
--
-- Objective:
-- Rank countries by their latest available
-- primary education completion rate.
--
-- Indicator:
-- CR.1
--
-- Important:
-- Each country is ranked using its latest available year.
-- Years may differ between countries.
--
-- ============================================================

WITH latest_observations AS (

    SELECT
        d.country_id,
        c.country_name_en,
        d.year,
        d.value,

        ROW_NUMBER() OVER (
            PARTITION BY d.country_id
            ORDER BY d.year DESC, d.value DESC
        ) AS row_number

    FROM sdg.data_national AS d

    LEFT JOIN sdg.country AS c
        ON d.country_id = c.country_id

    WHERE
        d.indicator_id = 'CR.1'
        AND d.year BETWEEN 2000 AND 2026
        AND d.value IS NOT NULL
),

country_ranking AS (

    SELECT
        country_id,
        country_name_en,
        year,
        value,

        DENSE_RANK() OVER (
            ORDER BY value DESC
        ) AS education_rank

    FROM latest_observations

    WHERE row_number = 1
)

SELECT
    education_rank,
    country_id,
    country_name_en,
    year AS latest_available_year,

    ROUND(
        value::NUMERIC,
        2
    ) AS primary_completion_rate

FROM country_ranking

ORDER BY
    education_rank,
    country_id;


-- ============================================================
-- END OF SQL ANALYSIS
-- ============================================================
--
-- Project:
-- Global Education Analytics
--
-- Source:
-- UNESCO Institute for Statistics
--
-- Total SQL analyses:
-- 15
--
-- Database:
-- global_education_analytics
--
-- Schemas:
-- sdg
-- opri
--
-- ============================================================