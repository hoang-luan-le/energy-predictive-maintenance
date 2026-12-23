"""Score the temperature model on Wind Farm A under the Gate 2 rule.

Usage: python -m src.evaluation.run_temperature_model
"""

from itertools import product

import pandas as pd

from src.data.care_data import load_event_data, load_events
from src.evaluation.care import care_score, score_events
from src.evaluation.care_gate import check
from src.evaluation.tune_alarms import tune_and_apply
from src.models.temperature_model import excess_heat, flag_hot

# Hours of averaging, and the share of normal readings that stay below the limit.
SETTINGS = list(product([6, 24, 72], [0.95, 0.98, 0.99, 0.995, 0.999]))


def flag_events(events: pd.DataFrame, load=load_event_data) -> dict[tuple, pd.DataFrame]:
    """Train on each event separately and flag its readings under every setting."""
    parts = {setting: [] for setting in SETTINGS}
    for event_id in events["event_id"]:
        train, predict = load(event_id)
        train_excess, predict_excess = excess_heat(train, predict)
        for setting in SETTINGS:
            flags = flag_hot(train_excess, predict_excess, *setting).to_numpy()
            parts[setting].append(predict[["event_id", "id"]].assign(flag=flags))
        print(f"Event {event_id} done", flush=True)
    return {setting: pd.concat(tables) for setting, tables in parts.items()}


def main() -> None:
    events = load_events()
    flags, chosen = tune_and_apply(events, flag_events(events))
    scored = score_events(events, flags)

    print("\nSetting chosen for each turbine (hours, quantile):", chosen)
    print("\nScore:", {name: round(value, 3) for name, value in care_score(scored).items()})
    print("Gate 2 rule:", check(events, [flags]))
    details = events[["asset_id", "event_id", "event_description"]].merge(scored)
    print("\n" + details.sort_values(["asset_id", "event_id"]).round(3).to_string(index=False, na_rep="-"))


if __name__ == "__main__":
    main()
