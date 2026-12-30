import logging
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

from app.ml.features import build_training_set, feature_row
from app.ml.baselines import SeasonalNaiveForecaster

logger = logging.getLogger(__name__)
MIN_DAYS = 56

class LinearLagForecaster:
    algorithm = "linear_lags"

    def fit(self, history) -> "LinearLagForecaster":
        self.history = history
        self.fallback = None
        self.model = None
        self.train_rows = 0

        if len(history) < MIN_DAYS:
            logger.warning("Not enough days...(At least 56 days needed)")
            self.fallback = SeasonalNaiveForecaster(7).fit(history)
            return self

        model = LinearRegression()
        x,y = build_training_set(self.history)
        self.columns = list(x.columns)
        self.model = model.fit(x,y)
        self.train_rows = len(x)
        return self

    def predict(self, horizon: int) -> np.ndarray:
        if self.fallback is not None:
            return self.fallback.predict(horizon)

        copy_history = self.history.copy()
        last_date = copy_history.index[-1]

        prediction = []

        for i in range(1, horizon + 1):
            date = last_date + pd.Timedelta(days=i)
            row = feature_row(copy_history, date)
            data = pd.DataFrame([row])[self.columns]

            result = self.model.predict(data)[0]

            if result < 0:
                result = 0

            copy_history.loc[date] = result
            prediction.append(result)

        return np.array(prediction)
