"""Loading gold tables for modelling."""

import pytest

from src.data import care_data
from tests.test_pipeline import build


@pytest.fixture(scope="module")
def lake(tmp_path_factory):
    return build(tmp_path_factory.mktemp("care"))


def test_training_and_scoring_inputs_match_and_hold_no_answers(lake):
    train, predict = care_data.load_event_data(3, lake)
    assert len(train) == 29 and len(predict) == 10
    columns = list(care_data.model_inputs(train).columns)
    assert columns == list(care_data.model_inputs(predict).columns)
    assert not {"event_id", "asset_id", "id", "time_stamp", "in_known_fault"} & set(columns)


def test_events_carry_the_window_ids(lake):
    events = care_data.load_events(lake)
    assert events["event_id"].tolist() == [0, 3, 71]
    assert events["event_start_id"].eq(32).all()


def test_each_turbine_is_tested_once_and_never_tuned_on(lake):
    events = care_data.load_events(lake)
    tested = []
    for turbine, tuning, test in care_data.rotate_turbines(events):
        assert set(test["asset_id"]) == {turbine}
        assert turbine not in set(tuning["asset_id"])
        tested += test["event_id"].tolist()
    assert sorted(tested) == [0, 3, 71]


def test_readings_from_another_logged_fault_are_dropped(lake):
    # Event 71 trains across event 0's fault window: 6 of its 29 rows.
    assert len(care_data.load_event_data(71, lake)[0]) == 23
    assert len(care_data.load_event_data(71, lake, keep_known_faults=True)[0]) == 29
