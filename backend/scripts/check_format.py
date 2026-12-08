import sys
import pandas as pd

REQUIRED = ["date", "product", "units_sold"]

def check(path: str) -> list[str]:
    errors = []
    df = pd.read_csv(path)

    if list(df.columns) != REQUIRED:
        return [f"Columns must be exactly {REQUIRED}, got {list(df.columns)}"]

    dates = pd.to_datetime(
        df["date"],
        format = "%Y-%m-%d",
        errors = "coerce"
    )
    for i in df.index[dates.isna()]:
        errors.append(f"Row {i+2}: invalid date '{df.loc[i, 'date']}'")

    for i in df.index[df["product"].isna() | (df["product"].astype(str).str.strip() == "")]:
        errors.append(f"Row {i+2}: product is empty")

    units = pd.to_numeric(
        df["units_sold"],
        errors = "coerce"
    )
    for i in df.index[units.isna() | (units < 0) | (units % 1 != 0)]:
        errors.append(f"Row {i+2}: units_sold must be integer, got '{df.loc[i, 'units_sold']}'")

    dup = df.duplicated(["date", "product"], keep = "first")
    for i in df.index[dup]:
        errors.append(f"Row {i+2}: duplicated date and product")

    return errors 

if __name__ == "__main__":
    errs = check(sys.argv[1])
    print ("OK" if not errs else "\n".join(errs[:20]))