"""Prepare grouped source data for Excel, keeping all loan records local."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
keys = ["ApprovalFY", "BusinessType", "CollateralInd", "FixedorVariableInterestInd"]
money = ["GrossApproval", "GrossChargeOffAmount"]
parts = []
for chunk in pd.read_csv(ROOT / "data/processed/loans_clean.csv", chunksize=50_000,
                         usecols=keys + money + ["default_flag"]):
    chunk[money] = (chunk[money] * 100).round().astype("int64")
    parts.append(chunk.groupby(keys, dropna=False).agg(
        Loans=("default_flag", "size"), Defaults=("default_flag", "sum"),
        Approved=("GrossApproval", "sum"), GrossLoss=("GrossChargeOffAmount", "sum")))

summary = pd.concat(parts).groupby(level=keys).sum().reset_index()
summary[["Approved", "GrossLoss"]] = summary[["Approved", "GrossLoss"]] / 100
summary["CollateralInd"] = summary.CollateralInd.map({"Y": "Yes", "N": "No"})
summary["FixedorVariableInterestInd"] = summary.FixedorVariableInterestInd.map({"F": "Fixed", "V": "Variable"})
annual = pd.read_csv(ROOT / "reports/sql/query_02.csv")
by_year = summary.groupby("ApprovalFY").sum(numeric_only=True)
if summary.isna().any().any() or list(by_year.index) != list(annual.fiscal_year):
    raise ValueError("Check missing fields and fiscal years")
for field, sql_field in [("Loans", "loans"), ("Defaults", "defaults"), ("GrossLoss", "gross_loss_usd")]:
    if by_year[field].round(2).tolist() != annual[sql_field].round(2).tolist():
        raise ValueError(f"SQL mismatch for {field}")

summary.to_csv(ROOT / "data/interim/excel_groups.csv", index=False, float_format="%.2f")
print(len(summary), "rows verified against SQL")
