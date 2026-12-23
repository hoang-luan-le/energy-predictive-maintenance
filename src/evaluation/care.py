"""CARE score for early fault detection (Coverage, Accuracy, Reliability, Earliness).

Follows Gück, Roelofs and Faulstich (2024), https://doi.org/10.3390/data9120138.
Turbine status codes are not used: in Wind Farm A they come from the failure log,
and the dataset authors advise ignoring them when scoring.
"""

import numpy as np

# Below 1, so a false alarm costs more than a missed reading.
BETA = 0.5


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
