import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from app.ml.harness import evaluate_models, summarize
from app.ml.models import linear_lag_forecast, moving_average_forecast, seasonal_naive_forecast

MODELS = {
    "seasonal_naive_7 (last 7 days)": seasonal_naive_forecast,
    "moving average 7": lambda train, h: moving_average_forecast(train, h, 7),
    "moving average 28": lambda train, h: moving_average_forecast(train, h, 28),
    "linear + lags": linear_lag_forecast,
}

df = pd.read_csv("data/shop1_sales.csv", parse_dates=["date"])
results = evaluate_models(df, MODELS)
results.to_csv("data/eval_results.csv", index=False)   # data/ ignored by git
print(summarize(results, baseline="moving average 7").to_string())