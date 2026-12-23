"""Alarm settings are chosen without seeing the test turbine."""

import pandas as pd

from src.evaluation.tune_alarms import tune_and_apply

EVENTS = pd.DataFrame({
    "event_id": range(6), "asset_id": [1, 1, 2, 2, 3, 3],
    "event_label": ["anomaly", "normal"] * 3, "event_start_id": 0, "event_end_id": 99})


def flags(right_on):
    """Flag faults on the given turbines and normal periods on the others."""
    return pd.concat([pd.DataFrame({
        "event_id": e.event_id, "id": range(100),
        "flag": (e.event_label == "anomaly") == (e.asset_id in right_on)}) for e in EVENTS.itertuples()])


def test_a_setting_that_only_suits_the_test_turbine_is_not_chosen():
    settings = {"good on 1 only": flags([1]), "good on 2 and 3": flags([2, 3])}
    applied, chosen = tune_and_apply(EVENTS, settings)
    assert chosen[1] == "good on 2 and 3"
    # Turbine 1 therefore gets the wrong flags, which is the honest result.
    assert not applied.loc[applied["event_id"] == 0, "flag"].any()
    assert sorted(applied["event_id"].unique()) == list(range(6))
