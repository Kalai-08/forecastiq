import datetime as dt

import pytest

from app.services.alert_rules import check_stock

START = dt.date(2025, 1, 1)
DATES = [START + dt.timedelta(days=i) for i in range(28)]


def test_enough_stock_gives_no_alert():
    assert check_stock("Bread", DATES, [10.0] * 28, current_stock=280) is None  # demand = stock exactly


def test_stock_that_runs_out_gives_alert_with_dates():
    alert = check_stock("Bread", DATES, [10.0] * 28, current_stock=95)  # 9 full days, day 10 is short

    assert alert.stockout_date == START + dt.timedelta(days=9)
    assert alert.days_left == 9
    assert alert.reorder_by == START + dt.timedelta(days=6)   # 3 days lead time
    assert alert.severity == "warning"
    assert "Bread" in alert.message and "2025-01-10" in alert.message 


def test_already_too_late_is_critical_and_reorder_is_today():
    alert = check_stock("Milk", DATES, [10.0] * 28, current_stock=15)

    assert alert.severity == "critical"
    assert alert.reorder_by == START


def test_zero_stock_is_critical_from_day_one():
    alert = check_stock("Tea", DATES, [5.0] * 28, current_stock=0)

    assert alert.stockout_date == START and alert.days_left == 0
    assert alert.severity == "critical"


def test_far_away_stockout_is_only_info():
    alert = check_stock("Rice", DATES, [10.0] * 28, current_stock=250)  # runs out on day 26

    assert alert.severity == "info"


def test_thresholds_can_be_changed():
    alert = check_stock("Bread", DATES, [10.0] * 28, current_stock=95, lead_days=10)
    assert alert.severity == "critical"


def test_bad_input_is_rejected():
    with pytest.raises(ValueError):
        check_stock("X", DATES, [1.0] * 27, current_stock=5)
    with pytest.raises(ValueError):
        check_stock("X", DATES, [1.0] * 28, current_stock=5, lead_days=-1)