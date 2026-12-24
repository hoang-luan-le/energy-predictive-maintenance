"""Early warning from readings that don't fit the pattern of a healthy turbine.

A small network squeezes all sensors into four numbers and rebuilds them. It
learns from healthy readings only, so unusual ones are rebuilt badly. The layers
and training settings follow the ones published for Wind Farm A.
"""

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data.care_data import model_inputs
from src.models.normal_behaviour import above_expected

NOISE = 0.06


def rebuild_error(train: pd.DataFrame, predict: pd.DataFrame,
                  seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rebuilding error above what the weather and load explain, for both tables."""
    scale = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    healthy, scored = scale.fit_transform(model_inputs(train)), scale.transform(model_inputs(predict))
    network = MLPRegressor(hidden_layer_sizes=(25, 4, 25), activation="tanh", batch_size=64,
                           learning_rate_init=0.0018, max_iter=200, early_stopping=True,
                           n_iter_no_change=3, validation_fraction=0.25, random_state=seed)
    # Rebuilding clean readings from noisy ones stops the network from just copying.
    noise = np.random.default_rng(seed).normal(0, NOISE, healthy.shape)
    network.fit(healthy + noise, healthy)

    missed = network.predict(healthy) - healthy
    typical, spread = missed.mean(axis=0), missed.std(axis=0)

    def error(readings: np.ndarray) -> pd.DataFrame:
        scaled = (network.predict(readings) - readings - typical) / spread
        return pd.DataFrame({"error": np.sqrt((scaled ** 2).mean(axis=1))})

    return above_expected(train, predict, error(healthy), error(scored))
