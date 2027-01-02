import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from app.ml.metrics import mae, mape
from app.ml.split import time_split
from app.ml.baselines import SeasonalNaiveForecaster, MovingAverageForecaster
from app.ml.regression import LinearLagForecaster

TEST_DAYS = 28

df = pd.read_csv("data/shop1_sales.csv", parse_dates=["date"])
rows = []
for product, g in df.groupby("product"):
    s = g.sort_values("date").set_index("date")["units_sold"]
    train, test = time_split(s, TEST_DAYS)
    for name, pred in [
        ("seasonal_naive_7 (last 7 days)", SeasonalNaiveForecaster().fit(train).predict(TEST_DAYS)),
        ("moving average 7", MovingAverageForecaster(7).fit(train).predict(TEST_DAYS)),
        ("moving average 28", MovingAverageForecaster(28).fit(train).predict(TEST_DAYS)),
        ("linear + lags", LinearLagForecaster().fit(train).predict(TEST_DAYS)),
    ]:
        rows.append({"product": product, "model": name,
                     "MAE": round(mae(test, pred), 2), "MAPE %": round(mape(test, pred), 1)})

print(pd.DataFrame(rows).to_string(index=False))