"""Autoencoder."""

import pytest

from src.models.autoencoder import rebuild_error
from src.models.normal_behaviour import flag_high
from tests.test_temperature_model import readings


@pytest.fixture(scope="module")
def train():
    return readings(6000, "2022-01-01", 1)


def flagged(train, predict):
    return flag_high(*rebuild_error(train, predict), 6, 0.99).mean()


def test_a_sensor_that_breaks_the_pattern_is_flagged(train):
    healthy = readings(600, "2022-02-11 16:00", 2)
    # Colder, not hotter: the temperature model is built to ignore this.
    odd = healthy.assign(sensor_38=healthy["sensor_38"] - 15)
    assert flagged(train, odd) > 0.9
    assert flagged(train, healthy) < 0.1


def test_the_same_seed_gives_the_same_result(train):
    short = train.head(3100)
    first, second = rebuild_error(short, short, 1)[1], rebuild_error(short, short, 1)[1]
    assert first.equals(second)
