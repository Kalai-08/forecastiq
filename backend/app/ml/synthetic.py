import pandas as pd
import numpy as np

def make_sales(n_products, n_days, seed) -> pd.DataFrame:
    d = pd.date_range("2024-01-01", periods=n_days)
    t = np.arange(n_days)

    weekly_effect = np.array([0,1,2,3,4,15,16]) # Keeping high values for weekends for high demands
    s_day = weekly_effect[d.day_of_week]

    rng = np.random.default_rng(seed) #random number generator
    sigma = 5

    res = []
    for p in range(n_products):
        b = rng.uniform(20, 200)
        gamma = rng.uniform(-0.05, 0.3)
        eps = rng.normal(0,sigma, size=n_days) # noise: normal curve with mean 0 and std dev sigma
        units_sold = np.maximum(0,np.round(b + gamma*t + s_day + eps)).astype(int)

        mask = rng.random(n_days) < 0.02
        units_sold[mask] = 0

        res.append(pd.DataFrame({"date":d, "product_id":f"P{p}", "units_sold": units_sold}))

    return pd.concat(res, ignore_index=True) #pd.concat gives new dataframe
