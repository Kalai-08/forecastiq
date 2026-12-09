import pandas as pd

df = pd.read_csv("data/raw/train.csv", parse_dates = ["date"])

shop = df[(df["store"] == 1) & (df["item"] <= 5)].copy()
shop["product"] = "Item " + shop["item"].astype(str)
shop = shop.rename(columns = {"sales": "units_sold"})

out = shop[["date","product","units_sold"]].sort_values(["date","product"])
out.to_csv("data/shop1_sales.csv", index = False)

print(out.shape)
print(out.head())