# Loan charge-off prediction | Phase 5

Personal research on public SBA 7(a) data. The model ranks historical resolved approvals. The high-score group contains 960 repaid loans out of 1,118. The evidence supports investigating review prioritization only. Automatic rejection would miss 97.92% of charge-offs at this boundary.

## What was known when

The source has approval dates and no application timestamp. Approval date is the time proxy. The [SBA form mapping](https://caweb.sba.gov/library/pdf/1919_Mapping_03-2024.pdf) documents industry, organization type and business start information. The [SBA workbook](../../docs/7a_504_foia_data_dictionary.xlsx) identifies JobsSupported as a lender estimate at application. Historical field versions cannot be independently verified for each row. This is a retrospective simulation.

| Period | Included | Charge-offs | Rule |
| --- | ---: | ---: | --- |
| Train FY2010–14 | 38,437 | 3,037 | Resolved before 1 Oct 2014 |
| Validation FY2015–17 | 12,481 | 768 | Resolved before 1 Oct 2017 |
| Test FY2018–19 | 75,298 | 7,604 | Resolved by 30 Sep 2026 |
| Excluded from modeling | 305,066 | 23,082 | Earlier approvals resolved after their split's information cutoff |

Only earlier observed outcomes enter fitting or threshold selection. The exclusions favor loans that resolve quickly. Test outcomes have longer follow-up. The target is observed charge-off among resolved loans. Neither outstanding loans nor rejected applications have observable final outcomes in this cohort. Feature values reflect a later snapshot. These constraints limit generalization. The scores are uncalibrated.

## All 37 cleaned columns accounted for

| Role | Columns and treatment |
| --- | --- |
| Inputs | NaicsCode first three digits, BusinessType, BusinessAge as a startup indicator, JobsSupported as log(1 + jobs). Unknown age means no recorded startup flag. Age group labels changed across years. |
| Outcome or later information | AsOfDate, FirstDisbursementDate, LoanStatus, PaidInFullDate, ChargeOffDate, GrossChargeOffAmount, SoldSecMrktInd, loss_above_approval, zero_charge_off. Used only for cohort construction, checks, or evaluation where needed. |
| Target | default_flag, 1 for CHGOFF and 0 for PIF. |
| Time fields | ApprovalDate, ApprovalFY. Only ApprovalDate sets the split. |
| Approval terms and derived flags | GrossApproval, SBAGuaranteedApproval, ProcessingMethod, InitialInterestRate, FixedorVariableInterestInd, TermInMonths, RevolverStatus, CollateralInd, large_approval, long_term, high_rate. Final values may depend on underwriting. |
| Keys and lender data | loan_row_id, LocationID, BankName, BankFDICNumber, BankNCUANumber. Lender assignment may change. |
| Constant, redundant or sparse | Program, NaicsDescription, FranchiseCode, FranchiseName, high_jobs. |

Borrower identity and geographic fields were removed during cleaning. Gender, race and location are excluded. Group fairness cannot be established from these results.

## Validation and held-out results

Encoders fit only on training rows. Logistic regression uses one-hot categories. Histogram gradient boosting uses categorical splits. Validation ROC-AUC favored boosting (0.6094 vs 0.5932). Both models stayed frozen for testing.

Assumed validation limits for this exercise are 2% of repaid loans rejected and 10% of all loans flagged for review or rejection. Each model takes the widest score bands within those limits and keeps ties together. These choices are illustrative. No profit objective was estimated.

| Model | Test AUC | Reject cutoff | Precision | Recall | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic regression | 0.5599 | 0.166018 | 12.51% | 2.01% | 66,624 | 1,070 | 7,451 | 153 |
| Boosted trees | 0.5698 | 0.173941 | 14.13% | 2.08% | 66,734 | 960 | 7,446 | 158 |

Positive means score at or above the rejection cutoff. A review counts as negative in this binary comparison. Metrics compare each model at its own validation cutoff. Use the saved model boundaries at full precision for reproduction.

## Three-band simulation

| Band | Score (rounded boundaries) | Loans | Repaid | Charged off | Observed rate |
| --- | --- | ---: | ---: | ---: | ---: |
| Approve | Below 0.134144 | 68,184 | 61,536 | 6,648 | 9.75% |
| Review | From 0.134144 to below 0.173941 | 5,996 | 5,198 | 798 | 13.31% |
| Reject | At least 0.173941 | 1,118 | 960 | 158 | 14.13% |

The review group receives no assumed savings. In the separate binary scenarios below every loan at or above the threshold is declined.

| Cutoff | Charge-offs captured | Repaid loans declined | Gross charge-offs potentially avoided |
| --- | ---: | ---: | ---: |
| 0.10 | 2,522 | 18,299 | $298,673,013.41 |
| 0.15 | 414 | 2,411 | $46,960,514.50 |
| Validation reject cutoff | 158 | 960 | $13,782,010.11 |
| 0.20 | 36 | 218 | $2,128,103.69 |

Potential gross loss avoided sums historical gross charge-offs for declined loans, assuming those loans were never funded. It excludes recoveries, guarantee payouts, lost revenue, replacement lending and review expense. Actual net savings are unknown. Counts represent loan records, and a borrower may appear multiple times.

[Model metrics](metrics.csv) · [All cutoffs](cutoffs.csv) · [Bands](bands.csv) · [Split counts](split_counts.csv) · [Python](../../scripts/model.py)
