from collections import Counter
from pathlib import Path

import pandas as pd


csv_path = Path(__file__).parent / "data/raw/FOIA_7a_FY2010_FY2019_asof_260930.csv"
if not csv_path.is_file():
    raise SystemExit(f"Save the SBA CSV here first: {csv_path}")

# Read a small preview as text to preserve the original formatting.
preview = pd.read_csv(csv_path, nrows=5, dtype="string", keep_default_na=False)
if preview.empty or len(preview.columns) < 2:
    raise SystemExit("Check the download. Expected a CSV with loan records.")

row_count = 0
statuses = Counter()
missing = pd.Series(0, index=preview.columns)
types = {column: set() for column in preview.columns}

# Count missing values across all chunks and keep every inferred type.
with pd.read_csv(csv_path, chunksize=50_000, low_memory=False) as reader:
    for chunk in reader:
        row_count += len(chunk)
        statuses.update(chunk["LoanStatus"])
        missing += chunk.isna().sum()
        for column, dtype in chunk.dtypes.items():
            types[column].add(str(dtype))

print("Shape (rows, columns):", (row_count, len(preview.columns)))
print("Column names:", preview.columns.tolist())
print("\nColumn | Inferred types by chunk | Missing values")
for column in preview.columns:
    print(column, ", ".join(sorted(types[column])), missing[column], sep=" | ")

print("\nRaw loan status counts:", statuses)

# Hide names and addresses only in the preview shared in chat.
for column in preview.columns:
    if column.lower().startswith("borr") or "street" in column.lower():
        preview[column] = "[hidden]"

print("\nFirst 5 rows (one loan per column):")
print(preview.T.to_string())
