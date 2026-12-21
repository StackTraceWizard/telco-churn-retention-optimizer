
-- 01_schema.sql
-- Telco Churn Retention Optimizer
--
-- Creates the database and four core tables:
--   offers           Retention offer menu
--   customers        Customer details and actual churn outcome
--   services         Services subscribed to by each customer
--   customer_scores  Churn probability, estimated value and segment
--
-- Executed automatically by python/02_load_to_mysql.py.
--
-- IMPORTANT:
-- This is a fresh setup/reset script. It drops existing views and tables.
-- Running it again permanently deletes the data stored in those tables.
--
-- Financial values are in USD.
-- Retention save rates are business assumptions, not measured outcomes.

CREATE DATABASE IF NOT EXISTS churn_retention
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE churn_retention;


-- 1. Reset existing objects

DROP VIEW IF EXISTS vw_offer_summary;
DROP VIEW IF EXISTS vw_risk_value_matrix;
DROP VIEW IF EXISTS vw_tenure_curve;
DROP VIEW IF EXISTS vw_segment_summary;
DROP VIEW IF EXISTS vw_customer_360;

DROP TABLE IF EXISTS customer_scores;
DROP TABLE IF EXISTS services;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS offers;


-- 2. Retention offers

CREATE TABLE offers (
    offer_id            TINYINT       NOT NULL,
    offer_name          VARCHAR(60)   NOT NULL,
    driver              VARCHAR(60)   NOT NULL
        COMMENT 'Churn reason this offer targets',
    cost_per_customer   DECIMAL(8,2)  NOT NULL
        COMMENT 'Estimated offer cost in USD',
    assumed_save_rate   DECIMAL(4,3)  NOT NULL
        COMMENT 'Assumed share of at-risk customers retained',

    PRIMARY KEY (offer_id),

    CONSTRAINT chk_save_rate
        CHECK (assumed_save_rate BETWEEN 0 AND 1),

    CONSTRAINT chk_offer_cost
        CHECK (cost_per_customer >= 0)
) ENGINE=InnoDB;


-- 3. Customer details and actual churn outcome

CREATE TABLE customers (
    customer_id       VARCHAR(12)    NOT NULL,
    gender            VARCHAR(10)    NOT NULL,
    senior_citizen    TINYINT        NOT NULL,
    partner           VARCHAR(3)     NOT NULL,
    dependents        VARCHAR(3)     NOT NULL,
    tenure_months     SMALLINT       NOT NULL,
    tenure_band       VARCHAR(10)    NOT NULL,
    contract          VARCHAR(20)    NOT NULL,
    paperless_billing VARCHAR(3)     NOT NULL,
    payment_method    VARCHAR(30)    NOT NULL,
    monthly_charges   DECIMAL(8,2)   NOT NULL,
    total_charges     DECIMAL(10,2)  NOT NULL,
    churn_flag        TINYINT        NOT NULL
        COMMENT '1 = churned, 0 = stayed',

    PRIMARY KEY (customer_id),

    KEY idx_contract (contract),
    KEY idx_tenure_band (tenure_band),

    CONSTRAINT chk_churn_flag
        CHECK (churn_flag IN (0, 1)),

    CONSTRAINT chk_senior_citizen
        CHECK (senior_citizen IN (0, 1)),

    CONSTRAINT chk_tenure
        CHECK (tenure_months BETWEEN 0 AND 72),

    CONSTRAINT chk_monthly_charges
        CHECK (monthly_charges >= 0),

    CONSTRAINT chk_total_charges
        CHECK (total_charges >= 0)
) ENGINE=InnoDB;


-- 4. Customer services

CREATE TABLE services (
    customer_id         VARCHAR(12) NOT NULL,
    phone_service       VARCHAR(3)  NOT NULL,
    multiple_lines      VARCHAR(20) NOT NULL,
    internet_service    VARCHAR(12) NOT NULL,
    online_security     VARCHAR(20) NOT NULL,
    online_backup       VARCHAR(20) NOT NULL,
    device_protection   VARCHAR(20) NOT NULL,
    tech_support        VARCHAR(20) NOT NULL,
    streaming_tv        VARCHAR(20) NOT NULL,
    streaming_movies    VARCHAR(20) NOT NULL,
    num_addon_services  TINYINT     NOT NULL,

    PRIMARY KEY (customer_id),

    KEY idx_internet (internet_service),

    CONSTRAINT fk_services_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_addon_services
        CHECK (num_addon_services BETWEEN 0 AND 6)
) ENGINE=InnoDB;


-- 5. Model scores and retention recommendations

CREATE TABLE customer_scores (
    customer_id        VARCHAR(12)   NOT NULL,
    churn_probability  DECIMAL(5,4)  NOT NULL
        COMMENT 'Out-of-fold logistic regression churn probability',
    risk_tier          VARCHAR(6)    NOT NULL,
    value_12m          DECIMAL(10,2) NOT NULL
        COMMENT 'Monthly charges x gross margin x 12; estimated gross profit',
    value_tier         VARCHAR(4)    NOT NULL,
    segment            VARCHAR(30)   NOT NULL,
    expected_loss_12m  DECIMAL(10,2) NOT NULL
        COMMENT 'Churn probability x estimated 12-month gross profit',
    offer_id           TINYINT       NOT NULL
        COMMENT 'Recommended retention offer',

    PRIMARY KEY (customer_id),

    KEY idx_segment (segment),
    KEY idx_risk (risk_tier),

    CONSTRAINT fk_scores_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_scores_offer
        FOREIGN KEY (offer_id)
        REFERENCES offers (offer_id),

    CONSTRAINT chk_prob
        CHECK (churn_probability BETWEEN 0 AND 1),

    CONSTRAINT chk_risk_tier
        CHECK (risk_tier IN ('High', 'Medium', 'Low')),

    CONSTRAINT chk_value_tier
        CHECK (value_tier IN ('High', 'Low')),

    CONSTRAINT chk_value_12m
        CHECK (value_12m >= 0),

        CONSTRAINT chk_expected_loss
        CHECK (expected_loss_12m >= 0),

    CONSTRAINT chk_risk_tier
        CHECK (risk_tier IN ('High', 'Medium', 'Low')),

    CONSTRAINT chk_value_tier
        CHECK (value_tier IN ('High', 'Low'))
) ENGINE=InnoDB;

-- Views are created separately by sql/03_views.sql.
