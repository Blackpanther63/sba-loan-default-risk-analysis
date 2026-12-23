"""Build the resolved-loan cohort and report each exclusion once."""
from collections import Counter
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2010_FY2019_asof_260930.csv"
OUTPUT = ROOT / "data/interim/labeled_loans.csv"
REPORT = ROOT / "reports/phase1_counts.csv"
MIN_MONTHS = 24
LABELS = {"PIF": 0, "CHGOFF": 1}


def classify(chunk):
    status = chunk["LoanStatus"].str.replace(r"\s+", "", regex=True).str.upper()
    snapshot = pd.to_datetime(chunk["AsOfDate"], format="%Y-%m-%d", errors="raise")
    if snapshot.isna().any():
        raise ValueError("Missing snapshot date")
    start = pd.to_datetime(chunk["FirstDisbursementDate"], format="%Y-%m-%d", errors="coerce")

    # Status takes priority. Check follow-up only for loans with a known outcome.
    reason = status.map({"EXEMPT": "Unresolved", "CANCLD": "Cancelled", "COMMIT": "Undisbursed"})
    reason = reason.fillna("Unknown status")
    target = status.map(LABELS)
    resolved = target.notna()
    reason.loc[resolved] = "Missing or invalid disbursement date"
    dated = resolved & start.notna() & (start <= snapshot)
    reason.loc[dated] = "Under 24 months"
    eligible = dated & (start <= snapshot - pd.DateOffset(months=MIN_MONTHS))
    reason.loc[eligible] = status[eligible]

    loans = chunk.loc[eligible].copy()
    loans["default_flag"] = target[eligible].astype("int8")
    return loans, reason


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    total = 0
    kept = 0
    temporary = OUTPUT.with_suffix(".csv.tmp")
    # Preserve original strings, including codes with leading zeros.
    with temporary.open("w", encoding="utf-8", newline="") as file:
        with pd.read_csv(SOURCE, dtype="string", keep_default_na=False, chunksize=50_000) as reader:
            for chunk in reader:
                loans, reason = classify(chunk)
                loans.to_csv(file, index=False, header=(total == 0))
                counts.update(reason)
                total += len(chunk)
                kept += len(loans)

    if not kept or sum(counts.values()) != total or kept != counts["PIF"] + counts["CHGOFF"]:
        raise ValueError("Check the source file and cohort counts")
    summary = pd.DataFrame(counts.items(), columns=["category", "rows"])
    summary["included"] = summary["category"].isin(LABELS)
    report_temp = REPORT.with_suffix(".csv.tmp")
    summary.to_csv(report_temp, index=False)
    temporary.replace(OUTPUT)
    report_temp.replace(REPORT)
    print(summary.to_string(index=False))
    print("Source:", total, "Included:", kept, "Excluded:", total - kept)


if __name__ == "__main__":
    main()
