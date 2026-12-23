"""Temperature model."""

import numpy as np
import pandas as pd
import pytest

from src.models import temperature_model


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
    return temperature_model.excess_heat(train, readings(1000, "2022-03-01", 2, extra_heat=10))


def test_extra_heat_is_measured_on_the_right_part(hot):
    _, excess = hot
    assert abs(excess["sensor_11"].mean() - 10) < 0.5
    assert abs(excess["sensor_12"].mean()) < 0.5


def test_missing_temperatures_stay_missing(train):
    gappy = train.copy()
    gappy.loc[:9, "sensor_13"] = np.nan
    excess, _ = temperature_model.excess_heat(gappy, train.head(50))
    assert excess["sensor_13"].isna().sum() == 10
