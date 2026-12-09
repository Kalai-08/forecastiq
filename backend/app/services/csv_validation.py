from dataclasses import dataclass  # used to hold customize data classes
import pandas as pd

REQUIRED_COLUMNS = ["date", "product", "units_sold"]
MAX_ROWS = 100_000

@dataclass
class RowError:
    row: int
    message: str 

def validate_sales(df: pd.DataFrame) -> list[RowError]:
    if list(df.columns) != REQUIRED_COLUMNS:
        return [RowError(1, f"Columns must be exactly {REQUIRED_COLUMNS}")]
    if len(df) > MAX_ROWS:
        return [RowError(0, f"Too many rows (max {MAX_ROWS})")]

    errors: list[RowError] = []

    dates = pd.to_datetime(
            df["date"],
            format = "%Y-%m-%d",
            errors = "coerce"
        )
    for i in df.index[dates.isna()]:
        errors.append(RowError(i+2, f"invalid date '{df.loc[i, 'date']}'"))

    for i in df.index[df["product"].isna() | (df["product"].astype(str).str.strip() == "")]:
        errors.append(RowError(i+2, f"product is empty"))

    units = pd.to_numeric(
        df["units_sold"],
        errors = "coerce"
    )
    for i in df.index[units.isna() | (units < 0) | (units % 1 != 0)]:
        errors.append(RowError(i+2, f"units_sold must be an integer >= 0, got '{df.loc[i, 'units_sold']}'"))

    dup = df.assign(product = df["product"].str.strip()).duplicated(["date", "product"], keep = "first")
    for i in df.index[dup]:
        errors.append(RowError(i+2, f"duplicated date and product"))

    return sorted(errors, key = lambda e: e.row)


# call only after validate_sales returned no errors
def clean_sales(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["product"] = out["product"].str.strip()
    out["date"] = pd.to_datetime(
        out["date"],
        format = "%Y-%m-%d"
    ).dt.date 
    out["units_sold"] = pd.to_numeric(out["units_sold"]).astype(int) 
    return out.sort_values(["date", "product"]).reset_index(drop = True)  # remove old index and create new index 