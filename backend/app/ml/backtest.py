import pandas as pd

from app.ml.metrics import mae, wape
from app.ml.split import split_by_time
from app.ml.baselines import NaiveForecaster, SeasonalNaiveForecaster, MovingAverageForecaster
from app.ml.synthetic import make_sales


def evaluate_model(model, train: pd.Series, test: pd.Series) -> tuple[float, float]:
    """Fit on train only, forecast len(test) days, return (MAE, WAPE percent)."""
    pred = model.fit(train).predict(len(test))
    return mae(test, pred), wape(test, pred)

def fill_missing_days(data: pd.DataFrame) -> pd.DataFrame:
    """One row per prodcut per day. A day with no sales get 0."""
    parts = []
    for product_id, g in data.groupby("product_id"):
        s = g.set_index("date")["units_sold"].sort_index().asfreq("D", fill_value=0)
        parts.append(pd.DataFrame({"date":s.index, "product_id": product_id, "units_sold": s.values}))

    return pd.concat(parts, ignore_index=True)

def evaluate(models: dict, data: pd.DataFrame, horizon_days: int = 28, n_windows: int = 1) -> pd.DataFrame:
    """Backtest every model on every product over n_windows test periods of horizon_days.
    Window n_windows is the latest; each earlier window ends horizon_days before the next.
    Returns one row per product x window x model: product_id, model, mae, wape, window.
    """
    data = fill_missing_days(data)

    results, skipped = [], []
    for i in range(1, n_windows+1):
        d_offset = (n_windows - i)* horizon_days
        end_date = data["date"].max() - pd.Timedelta(days=d_offset)
        past = data[data["date"] <= end_date]
        train, test = split_by_time(past, horizon_days)

        for product_id, g in train.groupby("product_id"):
            test_g = test[test["product_id"] == product_id].set_index("date")["units_sold"]
            train_g = g.set_index("date")["units_sold"]

            if len(test_g) == 0:
                skipped.append(f"Product {product_id} has no sales in the test period")
                continue
            
            for model_name, model in models.items():
                mae_x, wape_x = evaluate_model(model, train_g, test_g)
                results.append(
                    {
                        "product_id": product_id,
                        "model": model_name,
                        "mae": mae_x,
                        "wape": wape_x,
                        "window": i
                    }
                )

    res = pd.DataFrame(results)
    res.attrs["skipped"] = skipped
    return res


def summarize(results: pd.DataFrame, baseline: str | None = None) -> pd.DataFrame:
    """Mean MAE and WAPE per model (each product counts equally), lowest MAE first."""

    if baseline is not None:
        res_copy = results.copy()
        baseline_mae = res_copy[res_copy["model"] == baseline].set_index(["product_id", "window"])["mae"]

        res_copy["baseline_mae"] = [baseline_mae[r,c] for r,c in zip(res_copy["product_id"], res_copy["window"])]
        res_copy["skill"] = 1 - res_copy["mae"]/res_copy["baseline_mae"]
        res_copy["win"] = res_copy["mae"] < res_copy["baseline_mae"]

        summary = res_copy.groupby("model").agg(
            mae=("mae", "mean"), wape=("wape", "mean"),
            skill=("skill", "mean"), win_rate=("win", "mean"),
        )
        return summary.sort_values("mae")
    
    summary = results.groupby("model")[["mae", "wape"]].mean()
    return summary.sort_values("mae")


if __name__ == "__main__":
    sales = make_sales(n_products=5, n_days=365, seed=42)

    models = {
        "naive_last": NaiveForecaster(),
        "seasonal_naive_7": SeasonalNaiveForecaster(),
        "moving_avg": MovingAverageForecaster(),
    }

    results = evaluate(models, sales)
    summary = summarize(results)

    print("Per product results:\n", results)
    print("\nSummary by model:\n", summary)