-- The Python runner writes UTF-8 tab-separated data and binds the file path.
CREATE TEMPORARY TABLE stage_loan (
    loan_row_id INT PRIMARY KEY,
    approval_date DATE NOT NULL,
    fiscal_year SMALLINT NOT NULL,
    business_type VARCHAR(60) NOT NULL,
    business_age VARCHAR(100) NOT NULL,
    naics_code VARCHAR(10) NOT NULL,
    industry_name VARCHAR(200) NOT NULL,
    gross_approval DECIMAL(16,2) NOT NULL,
    guaranteed_amount DECIMAL(16,2) NOT NULL,
    term_months SMALLINT,
    interest_rate DECIMAL(10,6),
    rate_type CHAR(1) NOT NULL,
    collateral CHAR(1) NOT NULL,
    revolving CHAR(1) NOT NULL,
    default_flag TINYINT NOT NULL,
    outcome_date DATE NOT NULL,
    gross_charge_off DECIMAL(16,2) NOT NULL,
    loss_above_approval TINYINT NOT NULL
);

LOAD DATA INFILE %s INTO TABLE stage_loan
CHARACTER SET utf8mb4 FIELDS TERMINATED BY '\t' LINES TERMINATED BY '\n';

-- The runner commits the refresh only after validation.
DELETE FROM fact_loan;
DELETE FROM dim_approval_date;
DELETE FROM dim_business;
DELETE FROM dim_industry;

INSERT INTO dim_approval_date
SELECT DISTINCT approval_date, fiscal_year FROM stage_loan;

INSERT INTO dim_business (business_type, business_age)
SELECT DISTINCT business_type, business_age FROM stage_loan;

INSERT INTO dim_industry (naics_code, industry_name)
SELECT DISTINCT naics_code, industry_name FROM stage_loan;

INSERT INTO fact_loan
SELECT s.loan_row_id, s.approval_date, b.business_id, i.industry_id,
       s.gross_approval, s.guaranteed_amount, s.term_months, s.interest_rate,
       s.rate_type, s.collateral, s.revolving, s.default_flag, s.outcome_date,
       s.gross_charge_off, s.loss_above_approval
FROM stage_loan s
JOIN dim_business b USING (business_type, business_age)
JOIN dim_industry i USING (naics_code, industry_name);
