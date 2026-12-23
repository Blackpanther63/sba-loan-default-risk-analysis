"""Load the clean CSV into the isolated project database and export query results."""
import csv
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from project_mysql import IMPORT, ROOT, start


SOURCE = ROOT / "data/processed/loans_clean.csv"
REPORTS = ROOT / "reports/sql"
COLUMNS = [
    "loan_row_id", "ApprovalDate", "ApprovalFY", "BusinessType", "BusinessAge",
    "NaicsCode", "NaicsDescription", "GrossApproval", "SBAGuaranteedApproval",
    "TermInMonths", "InitialInterestRate", "FixedorVariableInterestInd", "CollateralInd",
    "RevolverStatus", "default_flag", "outcome_date", "GrossChargeOffAmount", "loss_above_approval",
]


def prepare(path):
    total = defaults = 0
    approval = loss = Decimal(0)
    with SOURCE.open(encoding="utf-8", newline="") as source, path.open(
        "w", encoding="utf-8", newline=""
    ) as output:
        for row in csv.DictReader(source):
            row["outcome_date"] = row["ChargeOffDate"] or row["PaidInFullDate"]
            row["NaicsCode"] = row["NaicsCode"] or "Unknown"
            fields = []
            for column in COLUMNS:
                value = row[column]
                if not value and column not in ("TermInMonths", "InitialInterestRate"):
                    raise ValueError(f"Missing {column} in row {row['loan_row_id']}")
                escaped = value.replace("\\", "\\\\").replace("\t", "\\t")
                fields.append(escaped.replace("\n", "\\n").replace("\r", "\\r") or r"\N")
            output.write("\t".join(fields) + "\n")
            total += 1
            defaults += int(row["default_flag"])
            approval += Decimal(row["GrossApproval"])
            loss += Decimal(row["GrossChargeOffAmount"])
    if not total:
        raise ValueError("Empty input")
    return total, defaults, approval, loss


def statements(name):
    # Project SQL files use a semicolon only at the end of each statement.
    sql = (ROOT / "sql" / name).read_text(encoding="utf-8")
    return [part.strip() for part in sql.split(";") if part.strip()]


def refresh(cursor, path, expected):
    for query in statements("01_schema.sql"):
        cursor.execute(query)
    for query in statements("02_load.sql"):
        params = (path.as_posix(),) if "%s" in query else None
        cursor.execute(query, params)
        if cursor.warning_count:
            raise ValueError("Check MySQL warnings for " + query[:50])
    cursor.execute("""
        SELECT COUNT(*), SUM(default_flag), SUM(gross_approval), SUM(gross_charge_off)
        FROM fact_loan JOIN dim_business USING (business_id)
        JOIN dim_industry USING (industry_id) JOIN dim_approval_date USING (approval_date)
    """)
    actual = cursor.fetchone()
    if expected != actual:
        raise ValueError(f"CSV {expected} differs from SQL {actual}")
    print("Verified joined totals:", actual, flush=True)


def export(cursor, folder):
    queries = statements("03_business_queries.sql")
    if len(queries) != 10:
        raise ValueError("Expected ten queries")
    for number, query in enumerate(queries, 1):
        cursor.execute(query)
        with (folder / f"query_{number:02}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([column[0] for column in cursor.description])
            writer.writerows(cursor.fetchall())
        print("Query", number, "rows:", cursor.rowcount, flush=True)


def main():
    REPORTS.mkdir(parents=True, exist_ok=True)
    process, db = start()
    path = IMPORT / "loans.tsv"
    try:
        expected = prepare(path)
        with TemporaryDirectory(dir=REPORTS) as folder:
            with db.cursor() as cursor:
                refresh(cursor, path, expected)
                export(cursor, Path(folder))
            db.commit()
            for report in Path(folder).glob("*.csv"):
                report.replace(REPORTS / report.name)
    finally:
        path.unlink(missing_ok=True)
        db.rollback()
        with db.cursor() as cursor:
            cursor.execute("SHUTDOWN")
        db.close()
        process.wait(timeout=60)


if __name__ == "__main__":
    main()
