import numpy as np
import pandas as pd

from app.ml.evaluate import rolling_origin_splits
from app.ml.harness import evaluate_models, summarize


def test_splits_are_ordered_and_do_not_leak():
    s = pd.Series(range(300), index=pd.date_range("2025-01-01", periods=300))
    splits = rolling_origin_splits(s, test_days=28, n_windows=6)
    assert len(splits) == 6
    for train, test in splits:
        assert len(test) == 28
        assert train.index.max() < test.index.min()
    assert splits[-1][1].index[-1] == s.index[-1]
    ends = [t.index[-1] for _, t in splits]
    assert ends == sorted(ends)


def test_evaluate_and_summarize():
    idx = pd.date_range("2025-01-01", periods=200)
    df = pd.DataFrame({
        "date": list(idx) * 2,
        "product": ["A"] * 200 + ["B"] * 200,
        "units_sold": [10] * 400,
    })
    models = {
        "flat10": lambda tr, h: np.full(h, 10.0),
        "flat0": lambda tr, h: np.zeros(h),
    }
    res = evaluate_models(df, models, test_days=28, n_windows=3)
    assert len(res) == 2 * 3 * 2           # products x windows x models
    s = summarize(res, baseline="flat0")
    assert s.loc["flat10", "skill"] == 1.0
    assert s.loc["flat0", "skill"] == 0.0
    assert s.loc["flat10", "win_rate"] == 1.0