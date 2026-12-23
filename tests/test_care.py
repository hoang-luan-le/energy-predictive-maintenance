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
