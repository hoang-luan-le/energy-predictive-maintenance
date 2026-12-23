"""Read the gold tables for modelling."""

from pathlib import Path

import duckdb
import pandas as pd

from src.pipeline import LAKE

# Row details that a model must not learn from.
KEYS = ["event_id", "asset_id", "id", "time_stamp"]


def _read(table: str, lake: Path, where: str = "true") -> pd.DataFrame:
    path = (lake / "gold" / table / "data.parquet").as_posix()
    return duckdb.sql(f"SELECT * FROM '{path}' WHERE {where}").df()


def load_events(lake: Path = LAKE) -> pd.DataFrame:
    """One row per fault or normal period."""
    return _read("events", lake)


def load_event_data(event_id: int, lake: Path = LAKE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return one event's normal training readings and the readings to score."""
    where = f"event_id = {int(event_id)}"
    return _read("train_normal", lake, where), _read("predict", lake, where)


def model_inputs(readings: pd.DataFrame) -> pd.DataFrame:
    """Keep only the sensor columns."""
    return readings.drop(columns=[*KEYS, "in_known_fault"], errors="ignore")


def rotate_turbines(events: pd.DataFrame):
    """Yield (turbine, tuning events, test events), testing each turbine once.

    Files from one turbine overlap in time, so a turbine is never on both sides.
    """
    for turbine in sorted(events["asset_id"].unique()):
        is_test = events["asset_id"] == turbine
        yield turbine, events[~is_test], events[is_test]
