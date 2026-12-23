"""Score the baseline detectors on Wind Farm A.

Usage: python -m src.evaluation.run_care_baselines
"""

import pandas as pd

from src.data.care_data import load_event_data, load_events, model_inputs
from src.evaluation.care import care_score, score_events
from src.models import care_models

BASELINES = {
    "Flag nothing": care_models.flag_nothing,
    "Flag everything": care_models.flag_everything,
    "Coin flip": care_models.coin_flip,
    "Isolation forest": care_models.isolation_forest,
}


def run(detectors: dict, events: pd.DataFrame, load=load_event_data) -> dict[str, pd.DataFrame]:
    """Train and apply every detector separately on each event; return scored events."""
    predictions = {name: [] for name in detectors}
    for event_id in events["event_id"]:
        train, predict = load(event_id)
        for name, detect in detectors.items():
            predictions[name].append(predict[["event_id", "id"]].assign(
                flag=detect(model_inputs(train), model_inputs(predict))))
    return {name: score_events(events, pd.concat(parts)) for name, parts in predictions.items()}


def main() -> None:
    scored = run(BASELINES, load_events())
    summary = pd.DataFrame({name: care_score(events) for name, events in scored.items()}).T
    print(summary.round(3).to_string())


if __name__ == "__main__":
    main()
