import pandas as pd

from app.ml.metrics import mae, wape
from app.ml.split import split_by_time

def evaluate_model(model, train: pd.Series, test: pd.Series) -> tuple[float,float]:
    pred = model.fit(train).predict(len(test))
    return mae(test, pred), wape(test, pred)

def evaluate(models, data: pd.DataFrame, horizon_days : int = 28) -> pd.DataFrame:
    train, test = split_by_time(data, horizon_days)

    results=[]
    for product_id, g in train.groupby("product_id"):
        test_g = test[test["product_id"] == product_id].sort_values("date")["units"]
        train_g = g.sort_values("date")["units"]

        for model_name, model in models.items():
            mae_x, wape_x = evaluate_model(model, train_g, test_g)
            results.append(
                {
                    "product_id": product_id,
                    "model": model_name,
                    "mae": mae_x,
                    "wape": wape_x
                }
            )

    return pd.DataFrame(results)

def summarize(results: pd.DataFrame) -> pd.DataFrame:
    summary = results.groupby("model")[["mae", "wape"]].mean()

    return summary.sort_values("mae")