"""Limits, amount of light and watering, calculated from invented values."""
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.plant_manager import evaluate as ev

ZONE = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=ZONE)


def hours(days, value=lambda hour: 100.0, now=NOW):
    """Hourly means of the last days, up to now."""
    start = now.replace(minute=0) - timedelta(days=days)
    steps = int((now - start).total_seconds() // 3600)
    times = [start.astimezone(UTC) + timedelta(hours=i) for i in range(steps)]
    return {t.timestamp(): value(t.astimezone(ZONE).hour) for t in times}


DAY = lambda hour: 100.0 if 8 <= hour < 18 else 0.0


def test_amount_of_light():
    # 100 lx for 10 hours: 100 * 0.0185 * 36000 / 1000 = 67 mmol/m²
    assert ev.light(hours(9, DAY), NOW, ZONE) == {"sum": 67, "base": 0, "days": 7, "peak": 100}


def test_base_value_of_the_sensor_does_not_count():
    rows = hours(9, lambda hour: DAY(hour) + 150)
    assert ev.light(rows, NOW, ZONE) == {"sum": 67, "base": 150, "days": 7, "peak": 250}
    # One wrong value in one night changes next to nothing
    night = next(t for t in rows if datetime.fromtimestamp(t, ZONE).day == 27)
    assert ev.light({**rows, night: 0.0}, NOW, ZONE)["sum"] in range(67, 103)


def test_evening_lamps_count():
    lamp = lambda hour: 100.0 if 8 <= hour < 23 else 0.0
    assert ev.light(hours(9, lamp), NOW, ZONE)["sum"] == 100


def test_new_plants_are_rated_after_three_full_days():
    # The day of planting and today are not full days
    assert ev.light(hours(3), NOW, ZONE) == {}
    assert ev.light(hours(4), NOW, ZONE)["days"] == 3


def test_gaps_are_not_dark():
    day_and_night = lambda hour: 1000.0 if 8 <= hour < 16 else 0.0
    complete = hours(9, day_and_night)
    gap = {t: v for t, v in complete.items()
           if not (datetime.fromtimestamp(t, ZONE).day == 27 and 10 <= datetime.fromtimestamp(t, ZONE).hour < 14)}
    assert len(gap) == len(complete) - 4
    assert ev.light(gap, NOW, ZONE)["sum"] == ev.light(complete, NOW, ZONE)["sum"]
    # A day with a larger gap does not count at all
    gap = {t: v for t, v in complete.items()
           if not (datetime.fromtimestamp(t, ZONE).day == 27 and datetime.fromtimestamp(t, ZONE).hour >= 10)}
    assert ev.light(gap, NOW, ZONE) == {**ev.light(complete, NOW, ZONE), "days": 6}


def test_one_cloudy_day_changes_little():
    rows = hours(9, DAY)
    dark = {t: v / 10 if datetime.fromtimestamp(t, ZONE).day == 29 else v for t, v in rows.items()}
    assert ev.light(dark, NOW, ZONE)["sum"] == 58


def test_change_to_winter_time():
    now = datetime(2026, 10, 28, 12, 0, tzinfo=ZONE)
    assert ev.light(hours(9, DAY, now), now, ZONE)["sum"] == 67


@pytest.mark.parametrize(("rated", "level"), [
    ({}, 0),
    ({"sum": 100, "peak": 100}, -2),
    ({"sum": 550, "peak": 100}, -1),
    ({"sum": 700, "peak": 100}, 0),
    ({"sum": 700, "peak": 9000}, 1),
    ({"sum": 700, "peak": 11000}, 2),
])
def test_light_level(rated, level):
    limits = {"low2": 500, "low1": 600, "high1": 8000, "high2": 10000}
    assert ev.light_level(rated, limits) == level


def test_light_limits():
    lux = {"low2": 1500, "low1": 1800, "high1": 24000, "high2": 30000}
    # Without an amount per day the lux value is converted, about 1 lx = 1 mmol/m²
    assert ev.plant_limits({"light": lux}, None, "light") == {
        "low2": 1498, "low1": 1798, "high1": 24000, "high2": 30000}
    assert ev.plant_limits({"light": lux, "light_sum": {"low2": 700, "low1": 840}}, None, "light") == {
        "low2": 700, "low1": 840, "high1": 24000, "high2": 30000}
    assert ev.plant_limits({"light": lux}, {"light_sum": {"low1": 300}}, "light")["low2"] == 300


def test_own_limits():
    profile = {"moisture": {"low2": 15, "low1": 20, "high1": 55, "high2": 60}}
    assert ev.plant_limits(profile, None, "moisture") == profile["moisture"]
    # The other limit of the same side follows, critical never comes before the warning
    assert ev.plant_limits(profile, {"moisture": {"low1": 10}}, "moisture") == {
        "low2": 10, "low1": 10, "high1": 55, "high2": 60}
    assert ev.plant_limits(profile, {"moisture": {"low2": 25}}, "moisture")["low1"] == 25
    assert ev.plant_limits(profile, {"moisture": {"high1": 70}}, "moisture")["high2"] == 70
    assert ev.plant_limits({}, {"moisture": {"low1": 10}}, "moisture") == {"low1": 10}
    # Species that only know min and max
    assert ev.plant_limits({"moisture": {"min": 20, "max": 50}}, None, "moisture") == {
        "low1": 20, "low2": 16, "high1": 50, "high2": 60}


@pytest.mark.parametrize(("values", "index"), [
    ([20, 19, 18, 18, 30, 40, 39], 4),  # watered
    ([20, 18, 21, 19, 22, 20, 21], None),  # usual changes of a day
    ([20, 20, 5, 4, 20, 20, 19], None),  # the value dropped out for a while
    ([20, 20, 60, 20, 20, 20, 20], None),  # a single wrong value
    ([20, 20, 20, 20, 20, 20, 40], None),  # not certain yet, needs a second hour
])
def test_last_watered(values, index):
    rows = {i * 3600.0: float(v) for i, v in enumerate(values)}
    assert ev.last_watered(rows) == (None if index is None else index * 3600.0)


def test_last_watered_after_a_gap():
    rows = {0.0: 20.0, 3600.0: 20.0, 90 * 3600.0: 40.0, 91 * 3600.0: 41.0, 92 * 3600.0: 41.0}
    assert ev.last_watered(rows) == 90 * 3600.0


# ---------- Forecast for the next watering ----------
def drying(*phases):
    """Daily means, one list for each phase: (start, loss per day, days)."""
    values = [start - loss * day for start, loss, count in phases for day in range(count)]
    return {day: value for day, value in enumerate(values, 1)}


def until_dry(days, low1=15, level=None):
    return ev.days_until_dry(days, days[max(days)] if level is None else level, max(days) + 1, {"low1": low1})


def test_forecast_from_the_current_phase():
    days = drying((20, 1, 3), (40, 2, 8))  # the first phase is too short to count
    assert until_dry(days) == round((days[max(days)] - 15) / 2)


def test_forecast_right_after_watering_uses_earlier_phases():
    earlier = [(40, 2, 10), (40, 2, 10)]
    assert until_dry(drying(*earlier, (45, 9, 1))) == 15
    # Watered today: the daily means do not show it yet
    assert until_dry(drying(*earlier), level=45) == 15


def test_forecast_mixes_current_and_earlier_rate():
    days = drying((40, 1, 10), (50, 3, 8))
    assert until_dry(days) == round((days[max(days)] - 15) / 2)


def test_no_forecast():
    steady = drying((40, 0, 12))
    assert until_dry(steady) is None  # no trend
    assert until_dry(drying((40, 2, 3))) is None  # new plant
    assert until_dry(drying((20, 1, 9))) is None  # already too dry
    assert ev.days_until_dry(drying((40, 2, 9)), 24, 10, {}) is None  # no limit
