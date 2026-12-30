import pandas as pd

from app.ml.metrics import mae, mape
from app.ml.split import rolling_origin_splits


def evaluate_models(df: pd.DataFrame, models: dict, test_days: int = 28, n_windows: int = 6) -> pd.DataFrame:
    rows = []
    for product, g in df.groupby("product"):
        s = g.sort_values("date").set_index("date")["units_sold"]
        for w, (train, test) in enumerate(rolling_origin_splits(s, test_days, n_windows), start=1):
            for name, fn in models.items():
                pred = fn(train, test_days)
                # compare actual vs predicted and save to a row 
                rows.append({
                    "product": product, 
                    "window": w, 
                    "model": name,
                    "mae": mae(test, pred), 
                    "mape": mape(test, pred)
                })
    return pd.DataFrame(rows)


def summarize(results: pd.DataFrame, baseline: str) -> pd.DataFrame:
    base = results[results["model"] == baseline].set_index(["product", "window"])["mae"]
    r = results.copy()
    r["base_mae"] = [base[(p, w)] for p, w in zip(r["product"], r["window"])]
    r["skill"] = 1 - r["mae"] / r["base_mae"]
    r["win"] = r["mae"] < r["base_mae"]
    out = r.groupby("model").agg(MAE=("mae", "mean"), MAPE=("mape", "mean"),
                                 skill=("skill", "mean"), win_rate=("win", "mean"))
    return out.round(3).sort_values("skill", ascending=False)