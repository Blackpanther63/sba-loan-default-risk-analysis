"""Clean the Phase 1 cohort. Run from the project root with Python."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/interim/labeled_loans.csv"
OUTPUT = ROOT / "data/processed/loans_clean.csv"
REVIEW = ROOT / "data/interim/cleaning_review.csv"
LOG = ROOT / "reports/cleaning_log.csv"
DATES = ["AsOfDate", "ApprovalDate", "FirstDisbursementDate", "PaidInFullDate", "ChargeOffDate"]
MONEY = ["GrossApproval", "SBAGuaranteedApproval", "GrossChargeOffAmount"]
EXCLUDE = [
    "BorrName", "BorrStreet", "BorrCity", "BorrState", "BorrZip", "BankStreet",
    "BankCity", "BankState", "BankZip", "ProjectCounty", "ProjectState",
    "SBADistrictOffice", "CongressionalDistrict",
]


def clean(batch, seen, log):
    def record(issue, mask, action, reason):
        key = (issue, action, reason)
        log[key] = log.get(key, 0) + int(mask.sum())

    # Fingerprint every original field before removing identifying columns.
    repeats = []
    for row in batch.itertuples(index=False, name=None):
        fingerprint = sha256(repr(row).encode("utf-8")).digest()
        repeats.append(fingerprint in seen)
        seen.add(fingerprint)
    duplicate = pd.Series(repeats, index=batch.index)
    record("Exact repeat", duplicate, "Review extra copies", "No documented unique loan ID")
    df = batch.drop(columns=EXCLUDE)
    df.insert(0, "loan_row_id", batch.index + 1)
    for column in df.select_dtypes(include="string"):
        original = df[column]
        stripped = original.str.strip()
        changed = stripped != original
        if column == "LoanStatus":
            stripped = stripped.str.replace(r"\s+", "", regex=True).str.upper()
            changed = stripped != original
        if changed.any():
            record(column + " formatting", changed, "Normalize text", "Avoid split categories")
        df[column] = stripped.replace("", pd.NA)

    for column in DATES:
        original = df[column]
        df[column] = pd.to_datetime(original, format="%Y-%m-%d", errors="coerce")
        record(column + " parse failure", original.notna() & df[column].isna(),
               "Set null and check chronology", "Dates must be valid")

    for column in MONEY + ["InitialInterestRate", "TermInMonths", "JobsSupported", "ApprovalFY", "default_flag"]:
        original = df[column]
        text = original
        if column in MONEY:
            text = original.str.replace(r"[$,]", "", regex=True)
            record(column + " currency text", original != text, "Remove $ and commas", "Parse USD")
        number = pd.to_numeric(text, errors="coerce")
        record(column + " parse failure", original.notna() & number.isna(),
               "Set null and check required fields", "Avoid invented amounts")
        if column in MONEY:
            number = number.round(2)
        elif column != "InitialInterestRate":
            fractional = number.mod(1).ne(0)
            record(column + " fractional value", fractional, "Set null", "Whole numbers required")
            number = number.mask(fractional).astype("Int64")
        df[column] = number

    for column in ["BusinessAge", "BusinessType", "NaicsDescription", "BankName"]:
        unknown = df[column].isna() | df[column].eq("Unanswered")
        record(column + " missing or unanswered", unknown, "Use Unknown", "Keep other loan facts")
        df.loc[unknown, column] = "Unknown"
    for column in ["InitialInterestRate", "TermInMonths", "JobsSupported"]:
        invalid = df[column].lt(0) if column == "JobsSupported" else df[column].le(0)
        record(column + " nonpositive or invalid", invalid, "Set null", "Unreliable value, keep outcome")
        df.loc[invalid, column] = pd.NA

    # Each excluded row gets its first reason. Log counts for checks can overlap.
    reason = pd.Series("", index=df.index, dtype="string")
    reason.loc[duplicate] = "Exact repeat"

    def review(issue, mask):
        mask = mask.fillna(True)
        record(issue, mask, "Review", "Cannot verify loan or outcome")
        reason.loc[mask & reason.eq("")] = issue

    default = df["default_flag"].eq(1)
    approval = df["GrossApproval"]
    loss = df["GrossChargeOffAmount"]
    guarantee = df["SBAGuaranteedApproval"]
    start = df["FirstDisbursementDate"]
    end = df["ChargeOffDate"].where(default, df["PaidInFullDate"])
    review("Status and label mismatch", df["LoanStatus"].map({"CHGOFF": 1, "PIF": 0}).ne(df["default_flag"]) |
           ~df["LoanStatus"].isin(["CHGOFF", "PIF"]))
    review("Missing required date", df[DATES[:3]].isna().any(axis=1) | end.isna())
    review("Disbursement before approval", start < df["ApprovalDate"])
    review("Outcome before disbursement", end < start)
    review("Outcome after snapshot", end > df["AsOfDate"])
    review("Conflicting outcome dates", df["PaidInFullDate"].notna() & df["ChargeOffDate"].notna())
    review("Invalid amount", (approval <= 0) | (guarantee < 0) | (guarantee > approval) |
           (loss < 0) | (~default & (loss > 0)) | df[MONEY].isna().any(axis=1))

    # Review flags preserve reported values for reconciliation.
    checks = {
        "loss_above_approval": loss > approval,
        "zero_charge_off": default & (loss == 0),
        "large_approval": approval > 3_000_000,
        "high_jobs": df["JobsSupported"] > 100,
        "long_term": df["TermInMonths"] > 300,
        "high_rate": df["InitialInterestRate"] > 11,
    }
    for name, mask in checks.items():
        record(name, mask, "Flag only", "Unusual values can be genuine")
        df[name] = mask.astype("Int8")

    for column in df:
        missing = df[column].isna()
        if missing.any():
            record(column + " null after transforms", missing, "Keep null unless reviewed",
                   "Optional or unavailable fields must not be guessed")
    review_rows = df.loc[reason.ne(""), ["loan_row_id", "default_flag"]].copy()
    review_rows["reason"] = reason[reason.ne("")]
    return df.loc[reason.eq("")], review_rows


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    log = {}
    seen = set()
    total = kept = removed = 0
    with TemporaryDirectory(dir=ROOT) as folder:
        stage = Path(folder)
        with pd.read_csv(INPUT, chunksize=50_000, dtype="string", keep_default_na=False) as reader:
            for batch in reader:
                loans, review = clean(batch, seen, log)
                for frame, path in [(loans, OUTPUT), (review, REVIEW)]:
                    frame.to_csv(stage / path.name, mode="a", index=False, header=(total == 0))
                total += len(batch)
                kept += len(loans)
                removed += len(review)
        if not kept or kept + removed != total:
            raise ValueError("Row reconciliation failed")
        rows = [(issue, count, action, reason) for (issue, action, reason), count in log.items()]
        report = pd.DataFrame(rows, columns=["issue", "rows_affected", "action", "reason"])
        report.to_csv(stage / LOG.name, index=False)
        for path in [OUTPUT, REVIEW, LOG]:
            (stage / path.name).replace(path)
    print("Input:", total, "Clean:", kept, "Review:", removed)


if __name__ == "__main__":
    main()
