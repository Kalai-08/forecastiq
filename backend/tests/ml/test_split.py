import pandas as pd
import numpy as np

from app.ml.evaluate import time_split

def test_common_split(data: pd.DataFrame):
    test, train = np.random(data)
    assert len(test) == len(train)