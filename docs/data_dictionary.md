# SBA 7(a) loan data dictionary

Source: [SBA workbook, 7(a) tab](7a_504_foia_data_dictionary.xlsx). The first 42 fields follow the CSV header. The last field is derived. Types below describe intended meaning. Original fields stay as text during cohort selection. Keep leading zeros in codes.

## Eligibility

One record represents a loan approval. LocationID identifies a lender. The source has no documented unique loan key. Remove whitespace and uppercase LoanStatus for matching only. Exclude CANCLD (cancelled), COMMIT (undisbursed), EXEMPT (unresolved) and unknown statuses first. For PIF and CHGOFF require a valid first disbursement on or before 2024-09-30, exactly 24 months before the 2026-09-30 snapshot. This project rule allows two years of possible observation for both classes. Outcomes can occur later. This is a resolved-loan charge-off label, with selection bias from unresolved loans.

## Field guide

Use roles describe analysis purposes. Only independently confirmed application-time information can enter a model. Approval terms may be set after application. Exclude identity, location, sensitive attributes and their proxies from decisions.

| Field | Type or unit | Meaning | Role |
| --- | --- | --- | --- |
| AsOfDate | Date | SBA snapshot date | Follow-up cutoff |
| Program | Code | SBA loan program | Scope |
| LocationID | Code | Lender identifier, shared by many loans | Lender analysis only |
| BorrName | Text | Borrower name | Private |
| BorrStreet | Text | Borrower street | Private |
| BorrCity | Text | Borrower city | Location |
| BorrState | Code | Borrower state | Location |
| BorrZip | Code | Borrower ZIP code | Location |
| BankName | Text | Currently assigned bank | Lender analysis only |
| BankFDICNumber | Code | Lender FDIC certificate number | Lender analysis only |
| BankNCUANumber | Code | Credit union charter number | Lender analysis only |
| BankStreet | Text | Bank street | Location |
| BankCity | Text | Bank city | Location |
| BankState | Code | Bank state | Location |
| BankZip | Code | Bank ZIP code | Location |
| GrossApproval | USD | Total approved loan amount | Approval |
| SBAGuaranteedApproval | USD | SBA guarantee amount at approval | Approval |
| ApprovalDate | Date | Date approved | Time split |
| ApprovalFY | Integer | Approval fiscal year | Cohort |
| FirstDisbursementDate | Date | First release of funds | Eligibility only |
| ProcessingMethod | Category | Approval process | Approval |
| InitialInterestRate | Percent | Initial rate at approval, in percentage points | Approval |
| FixedorVariableInterestInd | Code | Fixed or variable rate | Approval |
| TermInMonths | Months | Loan term | Approval |
| NaicsCode | Code | Industry code | Business |
| NaicsDescription | Text | Industry description | Business |
| FranchiseCode | Code | Franchise identifier | Business |
| FranchiseName | Text | Franchise name if applicable | Business |
| ProjectCounty | Text | Project county | Location |
| ProjectState | Code | Project state | Location |
| SBADistrictOffice | Text | SBA district office | Location |
| CongressionalDistrict | Code | Project congressional district | Location |
| BusinessType | Category | Borrower legal structure | Business |
| BusinessAge | Category | Business age band | Business |
| LoanStatus | Code | Snapshot status, see rules below | Outcome only |
| PaidInFullDate | Date | Date fully repaid | Outcome only |
| ChargeOffDate | Date | SBA charge-off date | Outcome only |
| GrossChargeOffAmount | USD | Balance charged off across guaranteed and unguaranteed portions | Gross loss only |
| RevolverStatus | Code | Term or revolving credit, observed Y/N in preview, check mapping before use | Product |
| JobsSupported | Count | Jobs created plus retained as reported by lender | Business |
| CollateralInd | Code | Reported collateral backing | Loan analysis |
| SoldSecMrktInd | Code | Secondary market sale indicator | Post-approval |
| default_flag | Binary | Derived from LoanStatus, CHGOFF = 1 and PIF = 0 | Target only |

## Phase 2 output

The clean CSV drops all Borr fields, BankStreet, BankCity, BankState, BankZip, ProjectCounty, ProjectState, SBADistrictOffice and CongressionalDistrict. Read identifiers and codes as strings, especially FranchiseCode, LocationID, NaicsCode, BankNCUANumber and BankFDICNumber. Dates are ISO text in CSV. Blank means unavailable or inapplicable. Unknown denotes missing business or industry categories. LoanStatus uses PIF and CHGOFF.

| Added field | Meaning |
| --- | --- |
| loan_row_id | One-based record position in the Phase 1 CSV, valid only for that file order |
| loss_above_approval | Gross charge-off exceeds gross approval |
| zero_charge_off | CHGOFF status with zero reported charge-off |
| large_approval | Approval over USD 3 million |
| high_jobs | More than 100 jobs supported |
| long_term | More than 300 months |
| high_rate | Initial rate above 11 percent |

All six review flags use 1 for true, 0 for false and blank for unknown. The thresholds are project screening choices. Keep these fields and the row ID out of the model. The review CSV points to original records by loan_row_id and gives one reason per exclusion. The cleaning log counts issues across all input records, so counts can overlap.
