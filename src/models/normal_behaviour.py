"""Steps shared by the models that learn how a healthy turbine behaves."""

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold, cross_val_predict

CONDITIONS = ["sensor_0", "wind_speed_3", "power_30", "sensor_18"]  # sensor_0: outside air, sensor_18: rpm

# An average over a nearly empty window swings enough to look like a fault.
MIN_FILLED = 0.9
READINGS_PER_HOUR = 6


def operating_conditions(readings: pd.DataFrame) -> pd.DataFrame:
    """Weather and load now, plus recent averages because parts heat up slowly."""
    now = readings.set_index("time_stamp")[CONDITIONS]
    recent = [now[["power_30", "sensor_0"]].rolling(f"{hours}h").mean().add_suffix(f"_{hours}h")
              for hours in (1, 6)]
    return pd.concat([now, *recent], axis=1)


def above_expected(train: pd.DataFrame, predict: pd.DataFrame, train_values: pd.DataFrame,
                   predict_values: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """How far each value sits above what the weather and load explain.

    Training readings are predicted by models that never saw that week, so their
    errors show how wrong the model is on new data.
    """
    train_inputs, predict_inputs = operating_conditions(train), operating_conditions(predict)
    weeks = (train_inputs.index - train_inputs.index[0]).days // 7
    train_excess = pd.DataFrame(index=train_inputs.index, columns=train_values.columns, dtype=float)
    predict_excess = pd.DataFrame(index=predict_inputs.index)
    for name in train_values:
        known = train_values[name].notna().to_numpy()
        inputs, actual = train_inputs[known], train_values[name].to_numpy()[known]
        model = HistGradientBoostingRegressor(early_stopping=False, random_state=0)
        expected = cross_val_predict(model, inputs, actual, groups=weeks[known], cv=GroupKFold(3))
        train_excess.loc[known, name] = actual - expected
        predict_excess[name] = (predict_values[name].to_numpy()
                                - model.fit(inputs, actual).predict(predict_inputs))
    return train_excess, predict_excess


def recent_score(train_excess: pd.DataFrame, predict_excess: pd.DataFrame,
                 hours: int) -> tuple[pd.Series, pd.Series]:
    """Average the excess over recent hours and keep the most unusual column.

    Each column is measured against its own normal spread, so they are comparable.
    Scoring continues from the training readings, and a column has no score until
    its window is nearly full.
    """
    needed = int(MIN_FILLED * hours * READINGS_PER_HOUR)
    recent = (pd.concat([train_excess, predict_excess])
              .rolling(f"{hours}h", min_periods=needed).mean())
    train_recent, predict_recent = recent.iloc[:len(train_excess)], recent.iloc[len(train_excess):]
    spread = train_recent.std()
    return (train_recent / spread).max(axis=1), (predict_recent / spread).max(axis=1)


def flag_high(train_excess: pd.DataFrame, predict_excess: pd.DataFrame,
              hours: int, quantile: float) -> pd.Series:
    """Flag readings that score above the given share of the turbine's normal readings."""
    normal, scored = recent_score(train_excess, predict_excess, hours)
    return scored > normal.quantile(quantile)
