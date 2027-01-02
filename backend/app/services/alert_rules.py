import datetime as dt
from dataclasses import dataclass
import numpy as np

@dataclass
class StockAlert:
    severity: str # critical, warning, info
    stockout_date: dt.date
    days_left: int
    reorder_by: dt.date
    message: str 

def check_stock(
        product: str,
        dates: list[dt.date],
        units: list[float],
        current_stock: int,
        lead_days: int = 3,
        warning_days: int = 14,
) -> StockAlert | None:
    if lead_days < 0 or warning_days < 0:
        raise ValueError("lead and warning days must be 0 or more")
    if len(dates) != len(units):
        raise ValueError("dates and units must have same length")
    if not units:
        return None

    stock = max(0, current_stock)
    cumulative = np.cumsum(units)  # cumsum: cumulative sum
    over = np.nonzero(cumulative > stock)[0]  # nonzero: return index of non zero elements
    if len(over) == 0:
        return None
    
    k = int(over[0])
    stockout_date = dates[k]
    days_left = k
    reorder_by = max(stockout_date - dt.timedelta(days=lead_days), dates[0])

    if days_left <= lead_days:
        severity = "critical"
    elif days_left <= warning_days:
        severity = "warning"
    else:
        severity = "info"

    message = (f"{product}: stock {stock} runs out on {stockout_date.isoformat()} (covers {days_left} days). Reorder by {reorder_by.isoformat()}.")

    return StockAlert(
        severity,
        stockout_date,
        days_left,
        reorder_by,
        message
    )