"""Apply the Gate 2 pass rule in docs/gate2_pass_rule.md."""

import numpy as np
import pandas as pd

from src.evaluation.care import care_score, score_events

STRONG_ABOVE = 0.65
MUST_BEAT = 0.95
SHUFFLES = 1000


def shuffles_beaten(events: pd.DataFrame, predictions: pd.DataFrame) -> float:
    """Share of label shuffles that score below the real labels."""
    is_fault = (events["event_label"] == "anomaly").to_numpy()
    # Score every event both ways once, so a shuffle only has to pick rows.
    as_fault = score_events(events.assign(event_label="anomaly"), predictions)
    as_normal = score_events(events.assign(event_label="normal"), predictions)

    def total(labels: np.ndarray) -> float:
        return care_score(pd.concat([as_fault[labels], as_normal[~labels]]))["care"]

    real = total(is_fault)
    rng = np.random.default_rng(0)
    shuffled = [total(rng.permutation(is_fault)) for _ in range(SHUFFLES)]
    # The margin stops rounding from turning a tie into a win.
    return float(np.mean(np.array(shuffled) < real - 1e-12))


def check(events: pd.DataFrame, runs: list[pd.DataFrame]) -> dict:
    """Average a model's runs (one per seed) and return its Gate 2 result."""
    care = float(np.mean([care_score(score_events(events, run))["care"] for run in runs]))
    beaten = float(np.mean([shuffles_beaten(events, run) for run in runs]))
    if beaten < MUST_BEAT:
        result = "stop"
    else:
        result = "strong" if care > STRONG_ABOVE else "weak"
    return {"care": care, "shuffles_beaten": beaten, "result": result}
