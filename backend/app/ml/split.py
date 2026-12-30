import pandas as pd

def split_by_time(df: pd.DataFrame, horizon_days: int = 28) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split by date: the last horizon_days are test, everything earlier is train.

    Why not a random split: in real use we only know the past and predict the
    future. A random split puts later days in train and earlier days in test,
    so the model peeks at the future (leakage). The test score then looks better
    than what we would get in real use.
    """
    cutoff = df["date"].max() - pd.Timedelta(days=horizon_days)
    train = df[df["date"] <= cutoff].copy()
    test = df[df["date"] > cutoff].copy()

    assert train['date'].max() < test['date'].min(), "Train and test dates overlap"
    return train, test

def time_split(series: pd.Series, test_days: int = 28):
    if not 0 < test_days < len(series):
        raise ValueError(f"test_days must be between 1 and {len(series) -1}, got {test_days}")
    return series.iloc[:-test_days], series.iloc[-test_days:]  # return remaining rows of test_days, return test_days

def rolling_origin_splits(series: pd.Series, test_days: int = 28, n_windows: int = 6, min_train: int = 1):
    if len(series) - n_windows * test_days < min_train:
        raise ValueError(f"{len(series)} days is too short for {n_windows} windows of {test_days} days with at least {min_train} training days")
    splits = []
    for w in range(n_windows - 1, -1, -1):
        end = len(series) - w * test_days
        splits.append((series.iloc[: end - test_days], series.iloc[end - test_days : end]))
    return splits