<h1 align="center">Loan Default Risk Analysis</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.14-3776AB?logo=python&amp;logoColor=white" alt="Python 3.14">
  <img src="https://img.shields.io/badge/MySQL-8.0-215477?logo=mysql&amp;logoColor=white" alt="MySQL 8.0">
  <img src="https://img.shields.io/badge/Excel-Data%20quality-217346" alt="Excel for data quality">
  <img src="https://img.shields.io/badge/Power%20BI-DAX-F2C811" alt="Power BI and DAX">
  <img src="https://img.shields.io/badge/scikit--learn-1.9.1-E87926?logo=scikitlearn&amp;logoColor=white" alt="scikit-learn 1.9.1">
  <a href="https://blackpanther63.github.io/sba-loan-default-risk-analysis/"><img src="https://img.shields.io/badge/GitHub%20Pages-Live-007D76?logo=github&amp;logoColor=white" alt="Live on GitHub Pages"></a>
</p>

<p align="center">
  <strong>Which loans were charged off most often, and would a risk score help a lender decide which applications to review?</strong><br>
  A personal analysis of 431,282 resolved SBA 7(a) loans approved in FY2010–2019.
</p>

<p align="center">
  <a href="https://blackpanther63.github.io/sba-loan-default-risk-analysis/"><strong>Explore the live dashboard</strong></a> &nbsp;·&nbsp;
  <a href="https://blackpanther63.github.io/sba-loan-default-risk-analysis/powerbi/LoanRisk%20Redesigned.pbix">Download Power BI</a> &nbsp;·&nbsp;
  <a href="excel/outputs/01a2a242-f2af-7790-86e8-7244fbd61080/Loan_Risk.xlsx">Excel workbook</a> &nbsp;·&nbsp;
  <a href="sql/03_business_queries.sql">10 SQL queries</a>
</p>

---

## Results snapshot

**Would I automate rejection? No.** The simulated rule would have declined **960 loans that were repaid** while capturing only **158 of 7,604 charge-offs** in the test set. I would first test whether the score helps a team prioritize manual review.

| Business question | Finding | Implication |
|---|---|---|
| How often did loans charge off? | 34,491 of 431,282 resolved loans **(8.00%)** | Use this as a benchmark for resolved approvals. Active loans are excluded. |
| How large was the exposure? | **$5.36 billion** in gross charge-offs against $148.73 billion approved | Recoveries and guarantee payouts are missing, so net loss is unknown. |
| Which loans merit closer attention? | Loans over $1 million had the lowest rate **(4.89%)** but the highest gross charge-offs **($1.95 billion)** | Track both how often a loss occurs and how much each event costs. |
| How useful was the score? | Test ROC-AUC **0.570** and rejection recall **2.08%** | Most charge-offs fell outside the reject band. |

## 📑 Table of contents

[About this project](#about-this-project) · [Dashboard guide](#dashboard-guide) · [Data and cleaning](#data-source-and-cleaning) · [Exploratory analysis](#exploratory-analysis) · [Statistical tests](#statistical-checks) · [Model evaluation](#model-design-and-evaluation) · [Technology stack](#technology-stack-and-quality-checks) · [Getting started](#getting-started) · [Repository structure](#repository-structure) · [Author](#author)

---

<a id="project-overview"></a>

## About this project

### Why did I choose loan default risk?

I wanted to explore a decision where both kinds of mistakes matter. A lender can approve a loan that later goes unpaid, or turn away a business that would have repaid in full. I chose this project to measure both outcomes and see where a credit team could make the best use of limited review time.

This is a personal portfolio project using public data. No bank commissioned the work. Each record represents a loan, and one borrower may have multiple loans. All amounts are in US dollars.

### Why did I choose the SBA 7(a) dataset?

I needed to answer two questions together. **How often did loans go unpaid, and how much money was involved?** The [US Small Business Administration](https://data.sba.gov/dataset/7a-504-foia) publishes approval dates, approved amounts, repayment status and gross charge-off amounts in one loan-level file. Its [data dictionary](docs/7a_504_foia_data_dictionary.xlsx) explains what those fields mean.

The file contained 545,751 records across ten approval years. That gave me enough history to train on older loans, test on newer ones and work through real data problems such as repeated records, inconsistent dates and unresolved outcomes.

**More questions about the analysis** — Select a question to expand the answer.

<details>
<summary><strong>What other datasets did I consider?</strong></summary>

I also considered SBA 504 loans and Freddie Mac mortgages. The 504 program splits project financing into multiple components. Freddie Mac provides monthly performance records that would need to be combined into a history for each mortgage. The 7(a) file let me focus directly on small-business loans and compare outcomes and amounts using the same record.

</details>

<details>
<summary><strong>Why use FY2010–2019 approvals when the snapshot is from 2026?</strong></summary>

The approval year tells us when the loan was approved. The snapshot date tells us how long we could observe it. For example, a loan approved in 2018 and charged off in 2023 belongs to the 2018 approval group and the 2023 loss total. Older approvals have more time to reach a final outcome, although follow-up still differs across years.

</details>

<details>
<summary><strong>How did I define default, and why did I exclude active loans?</strong></summary>

I used a recorded charge-off (CHGOFF) as a proxy for default and compared it with paid in full (PIF). A charge-off is an amount written off by the lender. An active loan could still end either way. Counting active loans as repaid would lower the estimated rate. The reported 8.00% therefore applies only to the [431,282 resolved loans that passed the checks](#data-source-and-cleaning).

</details>

<details>
<summary><strong>Why measure both the charge-off rate and the amount per charge-off?</strong></summary>

Loans up to $50,000 charged off more often than loans above $1 million (8.75% versus 4.89%). But each charge-off in the largest group averaged about 48 times as much. A team looking only at the rate could miss a major source of dollar exposure. See the [loan size comparison](#2-risk-drivers).

</details>

<details>
<summary><strong>Why use Python, MySQL, Excel and Power BI together?</strong></summary>

Python handled batch cleaning, statistical tests and modeling. MySQL produced repeatable business summaries. Excel let me check annual totals against those summaries using just 135 grouped rows. Power BI lets a reviewer filter by year and compare segments. I checked that the counts and gross amounts agreed across tools.

</details>

<details>
<summary><strong>Why compare two models and test them on later years?</strong></summary>

Logistic regression gave me a simple starting point. Boosted trees tested whether combinations of business characteristics improved risk ranking. Holding back FY2018–19 simulated using earlier information to assess later approvals. The test ROC-AUC improved only slightly, from 0.560 to 0.570. Both models struggled to separate the two outcomes. See the [model comparison](#model-design-and-evaluation).

</details>

<details>
<summary><strong>Why recommend a manual review pilot instead of automatic rejection?</strong></summary>

Of the 1,118 loans in the simulated reject group, 960 were repaid. The rule also missed 7,446 charge-offs. I would compare a small score-assisted review team with the existing process and track review time, missed charge-offs and repaid loans turned away. The [decision simulation](#3-approval-decision-simulation) shows the trade-off.

</details>

<details>
<summary><strong>What would I need before using this analysis in a real lending process?</strong></summary>

I would need verified application-time inputs, comparable follow-up periods, recoveries, guarantee payments and operating costs. This file cannot show how declined applicants would have performed. I would also test for unfair outcomes across groups, since excluding location, gender and race from the model cannot rule out indirect bias.

</details>

**Analysis workflow**

[Inspect the SBA file](inspect_loans.py) → [Define the target](scripts/build_target.py) → [Clean records](scripts/clean_loans.py) → [Query MySQL](sql/03_business_queries.sql) → [Explore patterns](reports/eda/findings.md) → [Test the model](reports/model/findings.md) → [Verify totals](scripts/excel_summary.py) → [Build the dashboard](scripts/powerbi.py)

## Dashboard guide

| Power BI page | What to look for | What to try |
|---|---|---|
| [01 · Portfolio overview](#1-portfolio-overview) | Why the highest rate and the largest dollar amount occurred in different cohorts | Compare FY2017 with FY2018. |
| [02 · Risk drivers](#2-risk-drivers) | How loan size, product and collateral relate to charge-offs | Select a product bar and compare the size bands. |
| [03 · Approval decisions](#3-approval-decision-simulation) | How many repaid loans the rule would decline | Select FY2019 and check the counts against the walkthrough. |

Pages 1 and 2 cover all 431,282 resolved approvals. Page 3 uses only the 75,298 held-out loans approved in FY2018–19. The screenshots use Indian digit grouping, so 4,31,282 means 431,282. Click any image to zoom in.

---

## 1. Portfolio overview

[![Portfolio overview with annual charge-off rates, gross charge-offs and business structure totals](images/01-portfolio-overview.png)](https://blackpanther63.github.io/sba-loan-default-risk-analysis/images/01-portfolio-overview.png?v=2)

[Open Portfolio Overview at full resolution (3,976 × 2,252)](https://blackpanther63.github.io/sba-loan-default-risk-analysis/images/01-portfolio-overview.png?v=2)

**What the cards measure.** Of 431,282 resolved loans, 34,491 were charged off and 396,791 were paid in full. The charge-off rate was 8.00%. Gross charge-offs totaled $5.36 billion against $148.73 billion approved. That equals 3.60 cents of reported gross charge-offs per dollar approved. The gross figure includes guaranteed and unguaranteed balances. Recoveries and actual guarantee payouts are unavailable, so the lender's net loss is unknown.

**Read the two charts together.** The line groups loans by the fiscal year of approval. The observed rate fell from 9.31% in FY2010 to 6.24% in FY2013, then reached 10.27% in FY2018. The bars peak a year earlier. FY2017 approvals generated $691.92 million in gross charge-offs versus $634.75 million for FY2018. The cohort with the highest rate need not cost the most because the number and size of loans also matter.

**Read the table.** Corporations accounted for 375,885 loans and 30,134 charge-offs. The Unknown group shows a striking 55.56% rate, but only 27 records have that label. Check the denominator before ranking segments. Use the Approval FY dropdown to inspect a single cohort and clear it to restore the full view.

**Business action.** Compare cohorts at equal time since disbursement and report the share still unresolved. A more recent cohort has had less time to mature. This chart alone cannot tell us whether underwriting improved or deteriorated.

[Portfolio totals](reports/sql/query_01.csv) · [Approval cohorts](reports/sql/query_02.csv) · [Business types by year](reports/sql/query_08.csv)

---

## 2. Risk drivers

[![Risk drivers with product and collateral comparisons and a table of loss severity by approval amount](images/02-risk-drivers.png)](https://blackpanther63.github.io/sba-loan-default-risk-analysis/images/02-risk-drivers.png?v=2)

[Open Risk Drivers at full resolution (3,976 × 2,252)](https://blackpanther63.github.io/sba-loan-default-risk-analysis/images/02-risk-drivers.png?v=2)

**What the cards measure.** The average gross amount per charge-off was $155,416.65. This uses the 34,491 charge-offs as the denominator. The 8.00% event rate uses all resolved loans. The 3.60% ratio compares two dollar totals. These metrics answer different questions.

**Product mix.** Variable-rate term loans recorded 19,157 charge-offs among 200,764 loans (9.54%). Fixed-rate term loans recorded 4,751 among 89,876 (5.29%). The revolving groups also differed, at 7.59% for variable and 4.75% for fixed. Select a product bar to inspect how its size mix changes. Compare approvals from similar years before attributing the gap to interest rates.

**Collateral.** Loans without reported collateral had a 10.32% rate versus 7.05% for secured loans. Secured loans still accounted for $4.48 billion in gross charge-offs, compared with $883.21 million without collateral. There were more than twice as many secured loans. Compare like-sized loans and borrower profiles before interpreting collateral as a protective factor.

| Approved amount | Loans | Charge-offs | Rate | Gross charge-offs | Mean per charge-off |
|---|---:|---:|---:|---:|---:|
| Up to $50k | 155,960 | 13,651 | 8.75% | $293.61m | $21,508 |
| Over $50k to $250k | 143,326 | 12,447 | 8.68% | $1,204.16m | $96,743 |
| Over $250k to $1m | 93,461 | 6,508 | 6.96% | $1,916.82m | $294,533 |
| Over $1m | 38,535 | 1,885 | 4.89% | $1,945.89m | $1,032,303 |

**Business action.** The largest band had the lowest frequency and the highest gross loss. A charge-off in that band averaged about 48 times the dollar amount in the smallest band. Test low-cost repayment outreach for smaller loans and stress-test concentration in large exposures. Compare outreach cost with measured outcomes before scaling it.

[Size results](reports/sql/query_05.csv) · [Collateral results](reports/sql/query_06.csv) · [Product results](reports/sql/query_07.csv)

---

## 3. Approval decision simulation

[![Held-out loan decisions with approve, review and reject rates, dollar amounts and outcomes](images/03-approval-decision.png)](https://blackpanther63.github.io/sba-loan-default-risk-analysis/images/03-approval-decision.png?v=2)

[Open Approval Decision at full resolution (3,976 × 2,252)](https://blackpanther63.github.io/sba-loan-default-risk-analysis/images/03-approval-decision.png?v=2)

**Who is included?** All 75,298 loans in this test were actually approved and later resolved. The model assigns hypothetical actions. The simulation cannot tell us how historically declined applicants would have performed. The test charge-off rate was 10.10%, compared with 8.00% across the full portfolio.

| Simulated action | Model score, rounded | Loans | Repaid | Charged off | Rate | Gross charge-offs |
|---|---|---:|---:|---:|---:|---:|
| Approve | Below 0.134144 | 68,184 | 61,536 | 6,648 | 9.75% | $1,000.42m |
| Review | From 0.134144 to below 0.173941 | 5,996 | 5,198 | 798 | 13.31% | $95.04m |
| Reject | At least 0.173941 | 1,118 | 960 | 158 | 14.13% | $13.78m |

**What the charts reveal.** The charge-off rate rises across bands, but most dollars sit in the approval band because it contains most loans. Even the highest band includes roughly six repaid loans for each charge-off. The manual queue would contain 5,996 loans, about 8% of the test population. No benefit is assumed from reviewing them.

**How to verify a filter.** Choose 2019 in Test FY. The dashboard should show 32,438 test loans, 2,506 reviews, 68 captured charge-offs and 406 repaid loans rejected. Select All to return to the screenshot.

**Decision.** The $13.78 million figure is historical gross exposure in the reject band under a never-funded assumption. Actual savings would depend on recoveries, guarantees, lost interest, operating costs and replacement lending. I would run a supervised pilot against the current review process and track review hours, missed charge-offs, repaid loans declined, net loss and fairness.

[Band totals](reports/model/bands.csv) · [Model audit](reports/model/findings.md) · [DAX measures](powerbi/measures.dax)

---

## Data source and cleaning

The [SBA 7(a) and 504 FOIA dataset](https://data.sba.gov/dataset/7a-504-foia) is the source. I used the [7(a) FY2010–19 CSV as of September 30, 2026](https://data.sba.gov/sites/default/files/uploaded_resources/FOIA_7a_FY2010_FY2019_asof_260930.csv). The snapshot matters because a later release can contain additional outcomes. See the [SBA dictionary](docs/7a_504_foia_data_dictionary.xlsx) and [project field guide](docs/data_dictionary.md).

| Processing stage | Rows | What changed |
|---|---:|---|
| Raw file | 545,751 | Inspected all 42 columns and checked missing values and status codes |
| Eligible | 432,010 | Excluded 113,741 records using one reason per record |
| Clean | 431,282 | Set aside another 728 records for data quality review |

- **Eligibility.** Excluded 66,746 cancellations, 46,688 unresolved records, 42 undisbursed loans, 262 missing or invalid disbursement dates and 3 with insufficient follow-up. A first disbursement by September 30, 2024 allows at least 24 months of possible observation. Outcomes after month 24 still count.
- **Target.** Normalize LoanStatus and assign CHGOFF = 1 and PIF = 0. Unresolved loans cannot safely be treated as repaid. A charge-off differs from a missed payment.
- **Review queue.** Set aside 293 additional exact copies, 418 disbursements before approval, 10 missing outcome dates, 5 outcomes before disbursement and 2 after the snapshot. The source lacks a documented unique loan identifier. Exact repeats remain reviewable. These 728 data exceptions are separate from the 5,996 simulated credit reviews.
- **Missing values.** Processed 50,000 rows per batch. Kept category gaps visible as Unknown, including 39,831 missing or unanswered business ages at input. Set 223 invalid terms and 5 invalid interest rates to null. Removed borrower identity and geographic fields from the clean analytical file.
- **Outliers.** Retained and flagged 1,229 charge-offs above the original approval. They account for $262.62 million, or 4.90% of reported gross charge-offs. Capping them without confirming the source would change the totals.

[Eligibility counts](reports/phase1_counts.csv) · [Cleaning log](reports/cleaning_log.csv) · [Outlier query](reports/sql/query_10.csv)

---

## Exploratory analysis

- **Business age.** Startups had a 9.75% charge-off rate versus 6.28% for businesses at least five years old. Age labels vary over time. Keep unknown and overlapping categories separate. [Age groups](reports/sql/query_04.csv)
- **Industry.** NAICS code 722511 accounted for $305.50 million, 5.70% of gross charge-offs. Another code, 722110, shares its full-service restaurant description. Reconcile code changes and compare loss share with lending share before drawing industry conclusions. [Industry ranking](reports/sql/query_03.csv)
- **Timing.** Calendar 2023 had 2,526 charge-offs totaling $671.73 million, compared with 3,615 and $522.19 million in 2022. The amount per event rose. This uses the date of charge-off, unlike the approval cohorts on page one. Calendar 2026 is partial. [Annual losses](reports/sql/query_09.csv)

### Statistical checks

| Comparison | Rate gap | 97.5% confidence interval | Two-sided p-value |
|---|---:|---:|---:|
| No reported collateral minus secured | +3.28 percentage points | +3.06 to +3.50 | <0.001 |
| Startup minus age 5+ years | +3.47 percentage points | +3.18 to +3.77 | <0.001 |

I used two-proportion z-tests with pooled standard errors and unpooled confidence intervals. A Bonferroni correction set the per-test significance level to 0.025. Gaps use unrounded counts. I chose the comparisons after exploring the data. The correction covers these two tests only. Repeat borrowers and shared lenders could make the intervals too narrow. Neither comparison establishes causation.

[Eight charts and business recommendations](reports/eda/findings.md) · [Test inputs and results](reports/eda/tests.csv)

---

## Model design and evaluation

**Features.** I used the first three digits of NAICS, business type, a startup indicator and log(1 + estimated jobs supported). Approval date approximates the unavailable application timestamp. Historical versions of inputs cannot be verified. Unknown age does not produce a positive startup flag.

**Leakage and fairness.** Status, payoff and charge-off dates, actual charge-off amount and other later fields are excluded from prediction. I also withheld finalized loan terms and lender identifiers. Location, gender and race do not enter the model. Other variables may still act as proxies. This analysis cannot establish fairness. See the [column-by-column feature audit](reports/model/findings.md).

| Split | Approval years | Outcome rule | Loans |
|---|---|---|---:|
| Train | FY2010–14 | Known by September 30, 2014 | 38,437 |
| Validation | FY2015–17 | Known by September 30, 2017 | 12,481 |
| Test | FY2018–19 | Known by September 30, 2026 | 75,298 |
| Excluded from modeling | Earlier years | Resolved after the applicable training or validation cutoff | 305,066 |

This time split keeps future labels out of fitting and threshold selection. It favors loans that resolve quickly in earlier years. Test loans had longer follow-up. Encoders were fitted on training data only. Logistic regression used one-hot categories. Histogram gradient boosting used categorical splits. I selected the tree model on validation AUC before scoring the test set.

| Model | Validation ROC-AUC | Test ROC-AUC | Reject precision | Reject recall |
|---|---:|---:|---:|---:|
| Logistic regression | 0.5932 | 0.5599 | 12.51% | 2.01% |
| Gradient-boosted trees | 0.6094 | 0.5698 | 14.13% | 2.08% |

**How the thresholds were set.** On validation data I allowed at most 2% of repaid loans to fall into reject and at most 10% of all loans into review plus reject. The algorithm kept tied scores together and used the widest bands within those illustrative limits. It did not optimize profit. Scores are uncalibrated. Use the [full-precision cutoffs](reports/model/metrics.csv) when reproducing the results.

| Test outcome | Reject | Approve or review |
|---|---:|---:|
| Charged off | 158 true positives | 7,446 false negatives |
| Repaid | 960 false positives | 66,734 true negatives |

Precision asks how many rejected loans actually charged off (158 / 1,118). Recall asks how many actual charge-offs were captured (158 / 7,604). A test AUC of 0.5698 indicates weak ranking. It does not describe the percentage classified correctly.

### What happens if the cutoff changes?

Here every loan at or above the threshold is declined. These are separate binary scenarios, each applied to the same test loans.

| Cutoff | Charge-offs captured | Repaid loans declined | Historical gross charge-offs in declined group |
|---|---:|---:|---:|
| 0.10 | 2,522 | 18,299 | $298.67m |
| 0.15 | 414 | 2,411 | $46.96m |
| Selected 0.173941 | 158 | 960 | $13.78m |
| 0.20 | 36 | 218 | $2.13m |

Lowering the cutoff to 0.10 captures many more charge-offs but declines over 18,000 repaid loans. Without revenue, recovery and servicing data there is no defensible net-profit ranking of these scenarios. [All tested cutoffs](reports/model/cutoffs.csv)

---

## Technology stack and quality checks

| Layer | Implementation and checks |
|---|---|
| Python | [Inspect](inspect_loans.py), [label](scripts/build_target.py) and [clean](scripts/clean_loans.py) the CSV. Reconcile eligible rows to clean plus review. |
| MySQL 8 | [Schema](sql/01_schema.sql) and [load](sql/02_load.sql) create one fact row per cleaned loan with approval date, business and industry dimensions. The [loader](scripts/load_mysql.py) validates joined counts and amounts before commit. |
| Business queries | [Ten queries](sql/03_business_queries.sql) cover portfolio totals, cohorts, sectors, age, size, collateral, product, business type, loss timing and unusual amounts. CTEs, LAG, DENSE_RANK and running sums support the comparisons. |
| Analysis | [EDA](scripts/eda.py) checks annual SQL counts against Python. [Modeling](scripts/model.py) exports split counts, metrics and scenarios. |
| Excel | [Summary script](scripts/excel_summary.py) checks 135 grouped rows against annual SQL totals. In the workbook use Summary B29 to choose a year and Quality F31:F35 to check reconciliation. PivotData supports pivots. XLOOKUP has an INDEX/MATCH fallback. |
| Power BI | [Generator](scripts/powerbi.py) builds 27 visuals and 19 DAX measures. Cohort filters Portfolio and Decisions through separate one-to-many relationships. Decision charts use test loans only. Money is aggregated in cents before conversion to USD. Rates divide totals instead of averaging group percentages. |
| Web | The [browser explorer](index.html) reads aggregate CSV exports and displays the three Power BI screenshots. Its filters use precomputed summaries. It does not run a credit decision service. |

---

## Getting started

**Explore without installing anything.** Open the [live site](https://blackpanther63.github.io/sba-loan-default-risk-analysis/) to select a fiscal year, compare eight cutoff scenarios and enlarge the Power BI screenshots. For cross-filtering between visuals, use the [Power BI Desktop file](https://blackpanther63.github.io/sba-loan-default-risk-analysis/powerbi/LoanRisk%20Redesigned.pbix).

### Reproduce the analysis locally

```powershell
git clone https://github.com/Blackpanther63/sba-loan-default-risk-analysis.git
Set-Location sba-loan-default-risk-analysis
```

1. Use Windows, Python 3.14 and MySQL Server 8.0. Set MYSQLD_PATH to mysqld.exe if installed outside the default MySQL 8.0 folder. Keep local port 33317 available. The loader starts a separate project instance, refreshes its tables and stops it.
2. Save the linked source CSV as `data/raw/FOIA_7a_FY2010_FY2019_asof_260930.csv`. The analysis used a 255,300,948-byte file with SHA-256 `39AA32B71FB5DBB4BFB178C9B3D597C92BB6903622027C2F8360D13E57D0ABB2`.
3. Run these commands from the repository root. Back up hand-edited Power BI definitions first.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe inspect_loans.py
.\.venv\Scripts\python.exe scripts/build_target.py
.\.venv\Scripts\python.exe scripts/clean_loans.py
.\.venv\Scripts\python.exe scripts/load_mysql.py
.\.venv\Scripts\python.exe scripts/eda.py
.\.venv\Scripts\python.exe scripts/model.py
.\.venv\Scripts\python.exe scripts/excel_summary.py
.\.venv\Scripts\python.exe scripts/powerbi.py
```

4. Check [SQL totals](reports/sql/query_01.csv) and [split counts](reports/model/split_counts.csv). Open [LoanRisk.pbip](powerbi/LoanRisk.pbip) with its sibling folders in Power BI Desktop and select Refresh now. A refresh reads the embedded aggregate snapshot. Run the generator again to change the source. The published PBIX, screenshots and Excel workbook are finished snapshots. The Excel script regenerates grouped CSV data only.
5. To preview the web explorer, serve only the public repository files with a local HTTP server in a clean checkout before downloading any private data. The deployed page requires no installation. See the [Power BI walkthrough in Hinglish](powerbi/Guide.md).

Raw loan files, database state, credentials, individual scores and fitted models are excluded from this repository. This project is for historical analysis and education. It does not make live lending recommendations.

---

## Repository structure

```text
sba-loan-default-risk-analysis/
├── docs/               SBA source dictionary and project field guide
├── excel/              Quality checks and grouped workbook
├── images/             Three full-resolution Power BI exports
├── powerbi/            PBIX, editable PBIP, semantic model and DAX
├── reports/
│   ├── eda/            Eight charts, findings and statistical tests
│   ├── model/          Time splits, performance, bands and cutoffs
│   └── sql/            Results from all ten business queries
├── scripts/            Python pipeline and report generators
├── sql/                Schema, load statements and business queries
├── inspect_loans.py    Raw data inspection
├── requirements.txt    Pinned Python dependencies
├── index.html          Interactive portfolio page
└── explorer.js         Year filters, cutoff comparisons and report tabs
```

## Author

**[Blackpanther63](https://github.com/Blackpanther63)** · Personal data analytics portfolio

[Explore the dashboard](https://blackpanther63.github.io/sba-loan-default-risk-analysis/) · [Review the findings](#results-snapshot) · [Report an issue](https://github.com/Blackpanther63/sba-loan-default-risk-analysis/issues)
