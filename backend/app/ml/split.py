import pandas as pd

def split_by_time(df: pd.DataFrame, horizon_days: int = 28) -> tuple[pd.DataFrame, pd.DataFrame]:
    cutoff = df["date"].max() - pd.Timedelta(days=horizon_days)
    train = df[df["date"] <= cutoff].copy()
    test = df[df["date"] > cutoff].copy()

    assert train['date'].max() < test['date'].min(), "Train and Test dates are overlap"
    return train, test