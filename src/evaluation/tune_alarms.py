"""Choose alarm settings on some turbines and apply them to another."""

import pandas as pd

from src.data.care_data import rotate_turbines
from src.evaluation.care import care_score, score_events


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
