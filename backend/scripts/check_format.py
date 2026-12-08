import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from app.services.csv_validation import validate_sales

df = pd.read_csv(sys.argv[1], dtype = str, keep_default_na = False)
errors = validate_sales(df)

if not errors:
    print("OK")
else:
    for e in errors[:20]:
        print(f"Row {e.row}: {e.message}")
    print(f"{len(errors)} error(s) total")