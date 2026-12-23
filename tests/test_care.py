"""CARE score parts on cases small enough to check by hand."""

import numpy as np
import pytest

from src.evaluation import care


def flags(text):
    """'0110' -> array of booleans."""
    return np.array([character == "1" for character in text])


@pytest.mark.parametrize("predicted, expected", [
    ("001100", 1.0),
    ("000000", 0.0),
    ("001000", 1.25 / 1.5),   # one hit, one miss
    ("001110", 2.5 / 3.5),    # two hits, one false alarm
])
def test_coverage(predicted, expected):
    assert care.coverage(flags(predicted), flags("001100")) == pytest.approx(expected)


def test_a_false_alarm_costs_more_than_a_miss():
    assert care.f_beta(5, 1, 0) < care.f_beta(5, 0, 1)


def test_accuracy_is_the_share_left_unflagged():
    assert care.accuracy(flags("0100")) == 0.75


def test_criticality_counts_up_down_and_stops_at_zero():
    assert care.criticality(flags("0110001")).tolist() == [0, 1, 2, 1, 0, 0, 1]


def test_criticality_matches_the_step_by_step_definition():
    predicted = np.random.default_rng(0).random(2000) < 0.5
    count, expected = 0, []
    for flag in predicted:
        count = count + 1 if flag else max(count - 1, 0)
        expected.append(count)
    assert care.criticality(predicted).tolist() == expected


def test_an_alarm_needs_twelve_hours_of_anomalies():
    assert not care.raises_alarm(np.ones(71, dtype=bool))
    assert care.raises_alarm(np.ones(72, dtype=bool))
    assert not care.raises_alarm(np.tile([True, False], 500))


def test_reliability_counts_events():
    # Two of three faults caught, one false alarm among two normal periods.
    assert care.reliability(flags("11100"), flags("11010")) == pytest.approx(2.5 / 3.75)


def test_earliness_rewards_the_first_half():
    first, second = flags("1" * 50 + "0" * 50), flags("0" * 50 + "1" * 50)
    assert care.earliness(first) == pytest.approx(2 / 3, abs=0.01)
    assert care.earliness(second) == pytest.approx(1 / 3, abs=0.01)
    assert care.earliness(first | second) == pytest.approx(1)
    assert care.earliness(first & second) == 0
