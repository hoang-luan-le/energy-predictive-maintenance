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
