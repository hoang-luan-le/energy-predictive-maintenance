"""Early warning from parts that run hotter than the weather and load explain."""

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold, cross_val_predict

CONDITIONS = ["sensor_0", "wind_speed_3", "power_30", "sensor_18"]  # sensor_0: outside air, sensor_18: rpm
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

# An average over a nearly empty window swings enough to look like a fault.
MIN_FILLED = 0.9
READINGS_PER_HOUR = 6


def operating_conditions(readings: pd.DataFrame) -> pd.DataFrame:
    """Weather and load now, plus recent averages because parts heat up slowly."""
    now = readings.set_index("time_stamp")[CONDITIONS]
    recent = [now[["power_30", "sensor_0"]].rolling(f"{hours}h").mean().add_suffix(f"_{hours}h")
              for hours in (1, 6)]
    return pd.concat([now, *recent], axis=1)


def excess_heat(train: pd.DataFrame, predict: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Degrees above the expected temperature, for training and scoring readings.

    Training readings are predicted by models that never saw that week, so their
    errors show how wrong the model is on new data.
    """
    train_inputs, predict_inputs = operating_conditions(train), operating_conditions(predict)
    weeks = (train_inputs.index - train_inputs.index[0]).days // 7
    train_excess = pd.DataFrame(index=train_inputs.index, columns=list(TEMPERATURES), dtype=float)
    predict_excess = pd.DataFrame(index=predict_inputs.index)
    for sensor in TEMPERATURES:
        known = train[sensor].notna().to_numpy()
        inputs, actual = train_inputs[known], train[sensor].to_numpy()[known]
        model = HistGradientBoostingRegressor(early_stopping=False, random_state=0)
        expected = cross_val_predict(model, inputs, actual, groups=weeks[known], cv=GroupKFold(3))
        train_excess.loc[known, sensor] = actual - expected
        predict_excess[sensor] = (predict[sensor].to_numpy()
                                  - model.fit(inputs, actual).predict(predict_inputs))
    return train_excess, predict_excess


def heat_score(train_excess: pd.DataFrame, predict_excess: pd.DataFrame,
               hours: int) -> tuple[pd.Series, pd.Series]:
    """Average the excess over recent hours and keep the most unusual part.

    Each part is measured against its own normal spread, so parts are comparable.
    Scoring continues from the training readings, and a part has no score until
    its window is nearly full.
    """
    needed = int(MIN_FILLED * hours * READINGS_PER_HOUR)
    recent = (pd.concat([train_excess, predict_excess])
              .rolling(f"{hours}h", min_periods=needed).mean())
    train_recent, predict_recent = recent.iloc[:len(train_excess)], recent.iloc[len(train_excess):]
    spread = train_recent.std()
    return (train_recent / spread).max(axis=1), (predict_recent / spread).max(axis=1)


def flag_hot(train_excess: pd.DataFrame, predict_excess: pd.DataFrame,
             hours: int, quantile: float) -> pd.Series:
    """Flag readings hotter than the given share of the turbine's normal readings."""
    normal, scored = heat_score(train_excess, predict_excess, hours)
    return scored > normal.quantile(quantile)
