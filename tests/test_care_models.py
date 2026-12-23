"""Detectors and the baseline runner."""

import numpy as np
import pandas as pd

from src.evaluation import run_care_baselines
from src.evaluation.care import care_score
from src.models import care_models

EVENTS = pd.DataFrame({"event_id": [1, 2], "event_label": ["anomaly", "normal"],
                       "event_start_id": [0, 0], "event_end_id": [199, 199]})


def load(event_id):
    """Normal readings near 0; event 1 drifts far away while being scored."""
    rng = np.random.default_rng(event_id)
    def readings(rows, shift):
        return pd.DataFrame(rng.normal(shift, 1, (rows, 4)), columns=list("abcd")).assign(
            event_id=event_id, id=range(rows))
    return readings(2000, 0), readings(200, 8 if event_id == 1 else 0)


def scores(name, detector):
    return care_score(run_care_baselines.run({name: detector}, EVENTS, load)[name])


def test_extreme_detectors_score_zero():
    assert scores("nothing", care_models.flag_nothing)["care"] == 0
    assert scores("everything", care_models.flag_everything)["care"] == 0
