-- 01. What is the charge-off rate and gross loss for resolved loans?
SELECT COUNT(*) AS loans, SUM(default_flag) AS defaults,
       ROUND(100 * AVG(default_flag), 4) AS default_pct,
       SUM(gross_approval) AS approved_usd, SUM(gross_charge_off) AS gross_loss_usd,
       ROUND(100 * SUM(gross_charge_off) / NULLIF(SUM(gross_approval), 0), 4) AS loss_to_approval_pct
FROM fact_loan;

-- 02. How does the charge-off rate change by approval fiscal year?
WITH annual AS (
    SELECT fiscal_year, COUNT(*) AS loans, SUM(default_flag) AS defaults,
           100 * SUM(default_flag) / COUNT(*) AS default_pct, SUM(gross_charge_off) AS gross_loss_usd
    FROM fact_loan JOIN dim_approval_date USING (approval_date)
    GROUP BY fiscal_year
)
SELECT *, default_pct - LAG(default_pct) OVER (ORDER BY fiscal_year) AS change_pp
FROM annual ORDER BY fiscal_year;

-- 03. Which industry codes account for the most loss?
WITH industries AS (
    SELECT naics_code, COUNT(*) AS loans, SUM(default_flag) AS defaults,
           ROUND(100 * AVG(default_flag), 2) AS default_pct, SUM(gross_charge_off) AS gross_loss_usd
    FROM fact_loan JOIN dim_industry USING (industry_id)
    GROUP BY naics_code
)
SELECT *, DENSE_RANK() OVER (ORDER BY gross_loss_usd DESC) AS loss_rank,
       ROUND(100 * gross_loss_usd / NULLIF(SUM(gross_loss_usd) OVER (), 0), 2) AS portfolio_loss_pct
FROM industries ORDER BY gross_loss_usd DESC, naics_code LIMIT 10;

-- 04. How do outcomes vary with reported business age?
SELECT business_age, COUNT(*) AS loans, SUM(default_flag) AS defaults,
       ROUND(100 * AVG(default_flag), 2) AS default_pct, SUM(gross_charge_off) AS gross_loss_usd
FROM fact_loan JOIN dim_business USING (business_id)
GROUP BY business_age ORDER BY loans DESC;

-- 05. How do approval size bands compare on frequency and severity?
WITH bands AS (
    SELECT CASE WHEN gross_approval <= 50000 THEN '01 Up to 50k'
                WHEN gross_approval <= 250000 THEN '02 Over 50k to 250k'
                WHEN gross_approval <= 1000000 THEN '03 Over 250k to 1m'
                ELSE '04 Over 1m' END AS size_band, default_flag, gross_charge_off
    FROM fact_loan
)
SELECT size_band, COUNT(*) AS loans, SUM(default_flag) AS defaults,
       ROUND(100 * AVG(default_flag), 2) AS default_pct, SUM(gross_charge_off) AS gross_loss_usd,
       ROUND(SUM(gross_charge_off) / NULLIF(SUM(default_flag), 0), 2) AS loss_per_default_usd
FROM bands GROUP BY size_band ORDER BY size_band;

-- 06. How does loss compare by reported collateral status?
SELECT collateral, COUNT(*) AS loans, SUM(default_flag) AS defaults,
       ROUND(100 * AVG(default_flag), 2) AS default_pct, SUM(gross_charge_off) AS gross_loss_usd,
       ROUND(100 * SUM(gross_charge_off) / NULLIF(SUM(gross_approval), 0), 2) AS loss_to_approval_pct
FROM fact_loan GROUP BY collateral ORDER BY collateral;

-- 07. How do fixed and variable rates compare across product types?
SELECT rate_type, revolving, COUNT(*) AS loans, SUM(default_flag) AS defaults,
       ROUND(AVG(interest_rate), 2) AS avg_rate_pct, ROUND(100 * AVG(default_flag), 2) AS default_pct,
       SUM(gross_charge_off) AS gross_loss_usd
FROM fact_loan GROUP BY rate_type, revolving ORDER BY rate_type, revolving;

-- 08. Which business types have the most charge-offs in each approval year?
WITH segments AS (
    SELECT fiscal_year, business_type, COUNT(*) AS loans, SUM(default_flag) AS defaults,
           ROUND(100 * AVG(default_flag), 2) AS default_pct, SUM(gross_charge_off) AS gross_loss_usd
    FROM fact_loan JOIN dim_approval_date USING (approval_date) JOIN dim_business USING (business_id)
    GROUP BY fiscal_year, business_type
)
SELECT *, DENSE_RANK() OVER (PARTITION BY fiscal_year ORDER BY defaults DESC) AS default_count_rank
FROM segments ORDER BY fiscal_year, default_count_rank, business_type;

-- 09. When were losses recorded? The final calendar year is partial.
WITH losses AS (
    SELECT YEAR(outcome_date) AS charge_off_year, COUNT(*) AS defaults, SUM(gross_charge_off) AS gross_loss_usd
    FROM fact_loan WHERE default_flag = 1 GROUP BY YEAR(outcome_date)
)
SELECT *, SUM(gross_loss_usd) OVER (ORDER BY charge_off_year) AS cumulative_loss_usd
FROM losses ORDER BY charge_off_year;

-- 10. How much reported loss comes from charge-offs above original approval?
SELECT loss_above_approval, COUNT(*) AS defaults, SUM(gross_charge_off) AS gross_loss_usd,
       SUM(GREATEST(gross_charge_off - gross_approval, 0)) AS excess_usd,
       ROUND(100 * SUM(gross_charge_off) / NULLIF(SUM(SUM(gross_charge_off)) OVER (), 0), 2) AS portfolio_loss_pct
FROM fact_loan WHERE default_flag = 1 GROUP BY loss_above_approval ORDER BY loss_above_approval;
