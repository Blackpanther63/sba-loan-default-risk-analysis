# Loan default risk | Exploratory analysis

Personal portfolio project using public [SBA 7(a) records](https://data.sba.gov/dataset/7a-504-foia). The analysis covers 431,282 resolved loans approved in FY2010–2019 and observed through September 30, 2026. Of these, 34,491 were charged off (8.00%). Gross charge-offs totalled $5.36 billion and include both guaranteed and unguaranteed balances. Recoveries and actual guarantee payments are unavailable.

## 1. Approval cohorts

![Charge-off rates by approval fiscal year](01_approval_year.png)

FY2018 had the highest observed rate (10.27%) and FY2013 the lowest (6.24%). Later cohorts had less time to resolve. Compare cohorts at equal time since disbursement and check the share still unresolved before drawing conclusions about underwriting.

## 2. Frequency by loan size

![Rates by approval amount](02_size_rate.png)

Loans up to $50,000 had an 8.75% charge-off rate. Loans above $1 million had a 4.89% rate. Track early repayment problems in smaller loans and compare the cost of outreach with potential savings.

## 3. Severity by loan size

![Gross loss per charge-off](03_size_severity.png)

Each charge-off averaged $1,032,303 in the largest band and $21,508 in the smallest. Include large exposures in portfolio stress tests. Use both frequency and dollars at risk when comparing bands.

## 4. Industry concentration

![Top industry codes](04_industry.png)

Full-service restaurants under code 722511 accounted for $305.5 million, or 5.70% of total gross charge-offs. Code 722110 has the same description. Reconcile code changes before reporting industry totals, then compare each industry's loss share with its share of lending.

## 5. Business age

![Selected business age categories](05_age.png)

Startups had a 9.75% rate, compared with 6.28% for businesses aged five years or more. Test whether a first-year cash-flow check helps startup borrowers. The chart shows six specific labels. Broad or overlapping age bands, ownership changes and unknown ages remain in the [full table](../sql/query_04.csv).

## 6. Collateral

![Rates by reported collateral](06_collateral.png)

Loans without reported collateral had a 10.32% rate versus 7.05% with collateral. Compare loans of similar size, age and product type before attributing this gap to collateral.

## 7. Product mix

![Rate type and revolving status](07_product.png)

Variable-rate term loans had a 9.54% rate versus 5.29% for fixed-rate term loans. Assess payment sensitivity under higher interest rates and compare results within each approval year.

## 8. Timing of losses

![Gross charge-offs by calendar year](08_loss_year.png)

Gross charge-offs peaked in 2023 at $671.73 million across 2,526 loans. In 2022 there were 3,615 charge-offs totalling $522.19 million. Investigate which large exposures drove the increase in loss per event. Compare 2026 with January–September of prior years because the snapshot ends in September.

## Two exploratory tests

Each two-sided two-proportion z test checks whether the two group rates are equal. We used unrounded loan counts, pooled standard errors for the test and unpooled standard errors for the interval. A Bonferroni correction for two comparisons sets the threshold at 0.025 per test and gives 97.5% intervals. Differences are first group minus second group.

| Comparison | First group | Second group | Gap in percentage points | 97.5% interval | z | Two-sided p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No reported collateral vs collateral | 12,913 / 125,074 | 21,578 / 306,208 | 3.28 | 3.06 to 3.50 | 36.01 | <0.001 |
| Startup vs 5+ years | 6,242 / 63,998 | 10,982 / 174,906 | 3.47 | 3.18 to 3.77 | 29.08 | <0.001 |

Both comparisons reject equal rates under the independent-loan assumption. Repeated borrowers or shared lenders may make the intervals too narrow. The comparisons were selected after exploring the data. The correction covers these two tests only. Differences in product mix and unresolved loans can affect the observed gaps. Use these associations to guide further analysis. They cannot establish cause or justify individual application decisions.

[Full test output](tests.csv) · [Python source](../../scripts/eda.py)
