import logging
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.ml.features import build_training_set
from app.ml.baselines import SeasonalNaiveForecaster

logger = logging.getLogger(__name__)
MIN_DAYS = 56

class LinearLagForecaster:
    def fit(self, history) -> "LinearLagForecaster":
        self.history = history
        self.fallback = None
        self.model = None

        if len(history) < MIN_DAYS:
            logger.warning("Not enough days...(At least 56 days needed)")
            self.fallback = SeasonalNaiveForecaster(7).fit(history)
            return self

        model = LinearRegression()
        x,y = build_training_set(self.history)
        self.columns = list(x.columns)
        self.model = model.fit(x,y)
        return self
