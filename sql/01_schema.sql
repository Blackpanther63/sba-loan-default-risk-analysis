CREATE DATABASE IF NOT EXISTS sba_portfolio CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
USE sba_portfolio;

CREATE TABLE IF NOT EXISTS dim_approval_date (
    approval_date DATE PRIMARY KEY,
    fiscal_year SMALLINT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_business (
    business_id INT AUTO_INCREMENT PRIMARY KEY,
    business_type VARCHAR(60) NOT NULL,
    business_age VARCHAR(100) NOT NULL,
    UNIQUE (business_type, business_age)
);

CREATE TABLE IF NOT EXISTS dim_industry (
    industry_id INT AUTO_INCREMENT PRIMARY KEY,
    naics_code VARCHAR(10) NOT NULL,
    industry_name VARCHAR(200) NOT NULL,
    UNIQUE (naics_code, industry_name)
);

CREATE TABLE IF NOT EXISTS fact_loan (
    loan_row_id INT PRIMARY KEY,
    approval_date DATE NOT NULL,
    business_id INT NOT NULL,
    industry_id INT NOT NULL,
    gross_approval DECIMAL(16,2) NOT NULL,
    guaranteed_amount DECIMAL(16,2) NOT NULL,
    term_months SMALLINT,
    interest_rate DECIMAL(10,6),
    rate_type CHAR(1) NOT NULL,
    collateral CHAR(1) NOT NULL,
    revolving CHAR(1) NOT NULL,
    default_flag TINYINT NOT NULL CHECK (default_flag IN (0,1)),
    outcome_date DATE NOT NULL,
    gross_charge_off DECIMAL(16,2) NOT NULL,
    loss_above_approval TINYINT NOT NULL,
    FOREIGN KEY (approval_date) REFERENCES dim_approval_date(approval_date),
    FOREIGN KEY (business_id) REFERENCES dim_business(business_id),
    FOREIGN KEY (industry_id) REFERENCES dim_industry(industry_id)
);
