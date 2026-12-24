"""Temperature model."""

import numpy as np
import pandas as pd
import pytest

from src.evaluation import tune_alarms
from src.models import normal_behaviour, temperature_model


def readings(rows, start, seed, extra_heat=0.0):
    """A turbine whose temperatures follow power and outside air."""
    rng = np.random.default_rng(seed)
    power = np.clip(np.sin(np.arange(rows) / 90) / 2 + 0.5 + rng.normal(0, 0.05, rows), 0, 1)
    table = pd.DataFrame({
        "time_stamp": pd.date_range(start, periods=rows, freq="10min"),
        "sensor_0": 15 + rng.normal(0, 1, rows), "wind_speed_3": 4 + 10 * power,
        "power_30": power, "sensor_18": 1000 + 600 * power})
    for sensor in temperature_model.TEMPERATURES:
        table[sensor] = 20 + 30 * power + table["sensor_0"] + rng.normal(0, 1, rows)
    table["sensor_11"] += extra_heat
    return table


@pytest.fixture(scope="module")
def train():
    return readings(6000, "2022-01-01", 1)


@pytest.fixture(scope="module")
def hot(train):
    return temperature_model.excess_heat(train, readings(1000, "2022-02-11 16:00", 2, extra_heat=10))


def test_extra_heat_is_measured_on_the_right_part(hot):
    _, excess = hot
    assert abs(excess["sensor_11"].mean() - 10) < 0.5
    assert abs(excess["sensor_12"].mean()) < 0.5


def test_missing_temperatures_stay_missing(train):
    gappy = train.copy()
    gappy.loc[:9, "sensor_13"] = np.nan
    excess, _ = temperature_model.excess_heat(gappy, train.head(50))
    assert excess["sensor_13"].isna().sum() == 10


def test_a_hot_part_is_flagged_and_a_healthy_or_cold_turbine_is_not(train, hot):
    train_excess, excess = hot
    assert normal_behaviour.flag_high(train_excess, excess, 24, 0.99).mean() > 0.95
    assert normal_behaviour.flag_high(train_excess, excess - 20, 24, 0.99).mean() == 0
    healthy = excess.assign(sensor_11=excess["sensor_11"] - 10)
    assert normal_behaviour.flag_high(train_excess, healthy, 24, 0.99).mean() < 0.1


def test_no_flags_until_the_average_has_enough_readings(train, hot):
    train_excess, excess = hot
    # Same readings a month later: nothing recent to average with at the start.
    after_gap = excess.set_axis(excess.index + pd.Timedelta(days=30))
    flags = normal_behaviour.flag_high(train_excess, after_gap, 24, 0.99)
    needed = int(0.9 * 24 * 6)
    assert not flags.iloc[:needed - 1].any()
    assert flags.iloc[needed:].mean() > 0.95


def test_runner_flags_every_event_under_every_setting():
    events = pd.DataFrame({"event_id": [1, 2]})

    def load(event_id):
        keys = {"event_id": event_id, "id": range(300)}
        return (readings(4000, "2022-01-01", event_id),
                readings(300, "2022-01-28 18:40", 9, 15 if event_id == 1 else 0).assign(**keys))
    flags = tune_alarms.flag_events(events, temperature_model.excess_heat, load)
    assert list(flags) == tune_alarms.SETTINGS
    rate = flags[(6, 0.99)].groupby("event_id")["flag"].mean()
    assert rate[1] > 0.95 and rate[2] < 0.1
