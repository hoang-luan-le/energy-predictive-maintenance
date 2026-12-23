"""Score the baseline detectors on Wind Farm A.

Usage: python -m src.evaluation.run_care_baselines [--keep-known-faults]
"""

import argparse
from functools import partial

import pandas as pd

from src.data.care_data import load_event_data, load_events, model_inputs
from src.evaluation.care import care_score, score_events
from src.evaluation.care_gate import check
from src.models import care_models

BASELINES = {
    "Flag nothing": care_models.flag_nothing,
    "Flag everything": care_models.flag_everything,
    "Coin flip": care_models.coin_flip,
    "Isolation forest": care_models.isolation_forest,
}


def run(detectors: dict, events: pd.DataFrame, load=load_event_data) -> dict[str, pd.DataFrame]:
    """Train and apply every detector separately on each event; return its flags."""
    predictions = {name: [] for name in detectors}
    for event_id in events["event_id"]:
        train, predict = load(event_id)
        for name, detect in detectors.items():
            predictions[name].append(predict[["event_id", "id"]].assign(
                flag=detect(model_inputs(train), model_inputs(predict))))
    return {name: pd.concat(parts) for name, parts in predictions.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep-known-faults", action="store_true",
                        help="train on readings from other logged faults, as published")
    args = parser.parse_args()

    events = load_events()
    load = partial(load_event_data, keep_known_faults=args.keep_known_faults)
    scored = {name: score_events(events, flags) for name, flags in run(BASELINES, events, load).items()}
    summary = pd.DataFrame({name: care_score(result) for name, result in scored.items()}).T
    print(summary.round(3).to_string())

    details = events[["asset_id", "event_id", "event_description"]].merge(scored["Isolation forest"])
    print("\nIsolation forest, event by event")
    print(details.sort_values(["asset_id", "event_id"]).round(3).to_string(index=False, na_rep="-"))

    seeds = {seed: partial(care_models.isolation_forest, seed=seed) for seed in range(5)}
    print("\nIsolation forest under the Gate 2 rule, averaged over 5 seeds")
    print(check(events, list(run(seeds, events, load).values())))


if __name__ == "__main__":
    main()
