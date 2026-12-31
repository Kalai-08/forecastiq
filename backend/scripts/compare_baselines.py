import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from app.ml.metrics import mae, mape
from app.ml.split import time_split
from app.ml.models import moving_average_forecast, seasonal_naive_forecast, linear_lag_forecast

TEST_DAYS = 28

df = pd.read_csv("data/shop1_sales.csv", parse_dates=["date"])
rows = []
for product, g in df.groupby("product"):
    s = g.sort_values("date").set_index("date")["units_sold"]
    train, test = time_split(s, TEST_DAYS)
    for name, pred in [
        ("seasonal_naive_7 (last 7 days)", seasonal_naive_forecast(train, TEST_DAYS)),
        ("moving average 7", moving_average_forecast(train, TEST_DAYS, 7)),
        ("moving average 28", moving_average_forecast(train, TEST_DAYS, 28)),
        ("linear + lags", linear_lag_forecast(train, TEST_DAYS)),
    ]:
        rows.append({"product": product, "model": name,
                     "MAE": round(mae(test, pred), 2), "MAPE %": round(mape(test, pred), 1)})

print(pd.DataFrame(rows).to_string(index=False))