"""Gate 2 pass rule."""

import pandas as pd

from src.evaluation import care_gate

FAULTS = 6
EVENTS = pd.DataFrame({
    "event_id": range(12), "event_label": ["anomaly"] * FAULTS + ["normal"] * 6,
    "event_start_id": 0, "event_end_id": 99})


def flags(flagged_events, share=1.0):
    """Flag the first part of each listed event and nothing else."""
    return pd.concat([pd.DataFrame({"event_id": e, "id": range(100)}).assign(
        flag=lambda d, e=e: (e in flagged_events) & (d["id"] < 100 * share)) for e in range(12)])


def test_a_perfect_detector_is_strong():
    result = care_gate.check(EVENTS, [flags(range(FAULTS))])
    assert result["result"] == "strong" and result["care"] == 1


def test_flags_unrelated_to_the_faults_are_stopped():
    # Three faults and three normal periods: no better than the shuffles.
    result = care_gate.check(EVENTS, [flags([0, 1, 2, 6, 7, 8])])
    assert result["result"] == "stop"


def test_runs_are_averaged():
    runs = [flags(range(FAULTS)), flags([])]
    assert care_gate.check(EVENTS, runs)["care"] == 0.5


def test_real_signal_with_a_low_score_is_weak(monkeypatch):
    monkeypatch.setattr(care_gate, "STRONG_ABOVE", 1.0)
    assert care_gate.check(EVENTS, [flags(range(FAULTS))])["result"] == "weak"


def test_silence_is_stopped():
    assert care_gate.check(EVENTS, [flags([])]) == {
        "care": 0.0, "shuffles_beaten": 0.0, "result": "stop"}
