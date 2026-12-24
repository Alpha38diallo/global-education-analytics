-- ============================================================
-- GLOBAL EDUCATION ANALYTICS
-- UNESCO UIS: SDG + OPRI
-- PostgreSQL Database Schema
-- Database: global_education_analytics
-- ============================================================

BEGIN;

-- ============================================================
-- 1. CREATE SCHEMAS
-- ============================================================

CREATE SCHEMA IF NOT EXISTS sdg;
CREATE SCHEMA IF NOT EXISTS opri;


-- ============================================================
-- 2. SDG TABLES
-- ============================================================

-- Countries

CREATE TABLE IF NOT EXISTS sdg.country (
    country_id TEXT,
    country_name_en TEXT,
    source_dataset TEXT,
    has_country INTEGER
);


-- National education observations

CREATE TABLE IF NOT EXISTS sdg.data_national (
    indicator_id TEXT,
    country_id TEXT,
    year INTEGER,
    value DOUBLE PRECISION,
    magnitude TEXT,
    qualifier TEXT,
    source_dataset TEXT,
    country_name_en TEXT,
    indicator_label_en TEXT,
    invalid_year INTEGER,
    has_value INTEGER,
    has_indicator INTEGER,
    has_country INTEGER
);


-- Regional education observations

CREATE TABLE IF NOT EXISTS sdg.data_regional (
    indicator_id TEXT,
    region_id TEXT,
    year INTEGER,
    value DOUBLE PRECISION,
    magnitude TEXT,
    qualifier TEXT,
    source_dataset TEXT,
    indicator_label_en TEXT,
    invalid_year INTEGER,
    has_value INTEGER,
    has_indicator INTEGER,
    has_region INTEGER
);


-- Indicator labels

CREATE TABLE IF NOT EXISTS sdg.label (
    indicator_id TEXT,
    indicator_label_en TEXT,
    source_dataset TEXT,
    has_indicator INTEGER
);


-- Indicator metadata

CREATE TABLE IF NOT EXISTS sdg.metadata (
    indicator_id TEXT,
    country_id TEXT,
    year INTEGER,
    type TEXT,
    metadata TEXT,
    source_dataset TEXT,
    country_name_en TEXT,
    indicator_label_en TEXT,
    invalid_year INTEGER,
    has_indicator INTEGER,
    has_country INTEGER
);


-- Regions

CREATE TABLE IF NOT EXISTS sdg.region (
    region_id TEXT,
    country_id TEXT,
    country_name_en TEXT,
    source_dataset TEXT,
    has_country INTEGER,
    has_region INTEGER
);


-- ============================================================
-- 3. OPRI TABLES
-- ============================================================

-- Countries

CREATE TABLE IF NOT EXISTS opri.country (
    country_id TEXT,
    country_name_en TEXT,
    source_dataset TEXT,
    has_country INTEGER
);


-- National education observations

CREATE TABLE IF NOT EXISTS opri.data_national (
    indicator_id TEXT,
    country_id TEXT,
    year INTEGER,
    value DOUBLE PRECISION,
    magnitude TEXT,
    qualifier TEXT,
    source_dataset TEXT,
    country_name_en TEXT,
    indicator_label_en TEXT,
    invalid_year INTEGER,
    has_value INTEGER,
    has_indicator INTEGER,
    has_country INTEGER
);


-- Regional education observations

CREATE TABLE IF NOT EXISTS opri.data_regional (
    indicator_id TEXT,
    region_id TEXT,
    year INTEGER,
    value DOUBLE PRECISION,
    magnitude TEXT,
    qualifier TEXT,
    source_dataset TEXT,
    indicator_label_en TEXT,
    invalid_year INTEGER,
    has_value INTEGER,
    has_indicator INTEGER,
    has_region INTEGER
);


-- Indicator labels

CREATE TABLE IF NOT EXISTS opri.label (
    indicator_id TEXT,
    indicator_label_en TEXT,
    source_dataset TEXT,
    has_indicator INTEGER
);


-- Indicator metadata

CREATE TABLE IF NOT EXISTS opri.metadata (
    indicator_id TEXT,
    country_id TEXT,
    year INTEGER,
    type TEXT,
    metadata TEXT,
    source_dataset TEXT,
    country_name_en TEXT,
    indicator_label_en TEXT,
    invalid_year INTEGER,
    has_indicator INTEGER,
    has_country INTEGER
);


-- Regions

CREATE TABLE IF NOT EXISTS opri.region (
    region_id TEXT,
    country_id TEXT,
    country_name_en TEXT,
    source_dataset TEXT,
    has_country INTEGER,
    has_region INTEGER
);


-- ============================================================
-- 4. TABLE DOCUMENTATION
-- ============================================================

COMMENT ON SCHEMA sdg IS
'UNESCO UIS Sustainable Development Goals education data';

COMMENT ON SCHEMA opri IS
'UNESCO UIS Other Policy Relevant Indicators education data';

COMMENT ON TABLE sdg.data_national IS
'SDG national education observations';

COMMENT ON TABLE opri.data_national IS
'OPRI national education observations';

COMMENT ON TABLE sdg.data_regional IS
'SDG regional education observations';

COMMENT ON TABLE opri.data_regional IS
'OPRI regional education observations';


-- ============================================================
-- 5. COMMIT
-- ============================================================

COMMIT;