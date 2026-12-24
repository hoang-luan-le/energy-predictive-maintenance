"""Early warning from parts that run hotter than the weather and load explain."""

import pandas as pd

from src.models.normal_behaviour import above_expected

TEMPERATURES = {
    "sensor_11": "Gearbox bearing",
    "sensor_12": "Gearbox oil",
    "sensor_13": "Generator bearing, drive end",
    "sensor_14": "Generator bearing, other end",
    "sensor_15": "Generator winding 1",
    "sensor_16": "Generator winding 2",
    "sensor_17": "Generator winding 3",
    "sensor_19": "Generator slip ring",
    "sensor_38": "Transformer phase 1",
    "sensor_39": "Transformer phase 2",
    "sensor_40": "Transformer phase 3",
    "sensor_41": "Hydraulic oil",
}


def excess_heat(train: pd.DataFrame, predict: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Degrees above the expected temperature, for training and scoring readings."""
    sensors = list(TEMPERATURES)
    return above_expected(train, predict, train[sensors], predict[sensors])
