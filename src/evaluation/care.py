"""CARE score for early fault detection (Coverage, Accuracy, Reliability, Earliness).

Follows Gück, Roelofs and Faulstich (2024), https://doi.org/10.3390/data9120138.
Turbine status codes are not used: in Wind Farm A they come from the failure log,
and the dataset authors advise ignoring them when scoring.
"""

import numpy as np
import pandas as pd

# Below 1, so a false alarm costs more than a missed reading.
BETA = 0.5
# Readings above zero before an alarm is raised: 72 x 10 minutes = 12 hours.
ALARM_AT = 72


def f_beta(hits: int, false_alarms: int, misses: int) -> float:
    """Combine precision and recall, favouring precision."""
    weight = BETA ** 2
    total = (1 + weight) * hits + weight * misses + false_alarms
    return float((1 + weight) * hits / total) if total else 0.0


def coverage(flags: np.ndarray, in_window: np.ndarray) -> float:
    """How well the flagged readings match one fault window."""
    return f_beta(hits=np.sum(flags & in_window),
                  false_alarms=np.sum(flags & ~in_window),
                  misses=np.sum(~flags & in_window))


def accuracy(flags: np.ndarray) -> float:
    """Share of a normal period's readings that were correctly left unflagged."""
    return float(1 - np.mean(flags))


def criticality(flags: np.ndarray) -> np.ndarray:
    """Count up for each flagged reading and down for each clear one, never below 0.

    Isolated spikes fade away; only a lasting problem builds up.
    """
    steps = np.cumsum(np.where(flags, 1, -1))
    # Subtracting the lowest point so far is what stops the count at zero.
    return steps - np.minimum(np.minimum.accumulate(steps), 0)


def raises_alarm(flags: np.ndarray) -> bool:
    """Whether flags last long enough to alert someone."""
    return bool(criticality(flags).max() >= ALARM_AT)


def reliability(is_fault: np.ndarray, alarmed: np.ndarray) -> float:
    """How well alarms separate faults from normal periods, one vote per event."""
    return coverage(alarmed, is_fault)


def earliness(window_flags: np.ndarray) -> float:
    """Reward flags in the first half of a fault window; credit then fades to zero."""
    count = len(window_flags)
    position = np.arange(count) / (count - 0.5)
    weights = np.minimum(1, 2 * (1 - position))
    return float(np.sum(window_flags * weights) / np.sum(weights))


def score_events(events: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    """Score each event from its flagged readings.

    events needs event_id, event_label, event_start_id and event_end_id.
    predictions needs event_id, id and a boolean flag for every prediction row.
    """
    rows = []
    for event in events.itertuples():
        readings = predictions[predictions["event_id"] == event.event_id].sort_values("id")
        flags = readings["flag"].to_numpy(dtype=bool)
        in_window = readings["id"].between(event.event_start_id, event.event_end_id).to_numpy()
        if not in_window.any():
            raise ValueError(f"Event {event.event_id} has no predictions in its window")
        is_fault = event.event_label == "anomaly"
        # Alarms after the event ends are too late to count.
        before_end = (readings["id"] <= event.event_end_id).to_numpy()
        rows.append({
            "event_id": event.event_id,
            "is_fault": is_fault,
            "coverage": coverage(flags, in_window) if is_fault else np.nan,
            "earliness": earliness(flags[in_window]) if is_fault else np.nan,
            "accuracy": np.nan if is_fault else accuracy(flags),
            "alarm": raises_alarm(flags[before_end]),
        })
    return pd.DataFrame(rows)


def care_score(scored: pd.DataFrame) -> dict[str, float]:
    """Average the parts into one score, counting accuracy twice."""
    parts = {
        "coverage": float(scored["coverage"].mean()),
        "accuracy": float(scored["accuracy"].mean()),
        "reliability": reliability(scored["is_fault"].to_numpy(), scored["alarm"].to_numpy()),
        "earliness": float(scored["earliness"].mean()),
    }
    if not scored["alarm"].any():
        total = 0.0  # A detector that never alarms is useless, however accurate.
    elif parts["accuracy"] <= 0.5:
        total = parts["accuracy"]  # Flags normal operation at least as often as not.
    else:
        total = (sum(parts.values()) + parts["accuracy"]) / 5
    return {"care": total, **parts}
