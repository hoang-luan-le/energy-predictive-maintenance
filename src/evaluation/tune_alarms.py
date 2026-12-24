"""Choose alarm settings on some turbines and apply them to another."""

from itertools import product

import pandas as pd

from src.data.care_data import load_event_data, rotate_turbines
from src.evaluation.care import care_score, score_events
from src.models.normal_behaviour import flag_high

# Hours of averaging, and the share of normal readings that stay below the limit.
SETTINGS = list(product([6, 24, 72], [0.95, 0.98, 0.99, 0.995, 0.999]))


def flag_events(events: pd.DataFrame, measure, load=load_event_data) -> dict[tuple, pd.DataFrame]:
    """Train on each event separately and flag its readings under every setting.

    measure takes (train, predict) readings and returns how unusual each one is.
    """
    parts = {setting: [] for setting in SETTINGS}
    for event_id in events["event_id"]:
        train, predict = load(event_id)
        train_excess, predict_excess = measure(train, predict)
        for setting in SETTINGS:
            flags = flag_high(train_excess, predict_excess, *setting).to_numpy()
            parts[setting].append(predict[["event_id", "id"]].assign(flag=flags))
        print(f"Event {event_id} done", flush=True)
    return {setting: pd.concat(tables) for setting, tables in parts.items()}


def tune_and_apply(events: pd.DataFrame, flags: dict) -> tuple[pd.DataFrame, dict]:
    """Return test flags for every event and the setting chosen for each turbine.

    flags maps each alarm setting to its flagged readings for all events. Each
    turbine gets the setting that scored best on the other turbines, so its own
    faults never influence its alarm limit.
    """
    scored = {setting: score_events(events, table) for setting, table in flags.items()}
    parts, chosen = [], {}
    for turbine, tuning, test in rotate_turbines(events):
        def tuning_score(setting):
            table = scored[setting]
            return care_score(table[table["event_id"].isin(tuning["event_id"])])["care"]
        chosen[turbine] = max(scored, key=tuning_score)
        table = flags[chosen[turbine]]
        parts.append(table[table["event_id"].isin(test["event_id"])])
    return pd.concat(parts), chosen
