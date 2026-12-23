"""Fault detectors. Each takes (train, predict) sensor tables and returns flags."""

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def flag_nothing(train: pd.DataFrame, predict: pd.DataFrame) -> np.ndarray:
    return np.zeros(len(predict), dtype=bool)


def flag_everything(train: pd.DataFrame, predict: pd.DataFrame) -> np.ndarray:
    return np.ones(len(predict), dtype=bool)


def coin_flip(train: pd.DataFrame, predict: pd.DataFrame) -> np.ndarray:
    return np.random.default_rng(len(train)).random(len(predict)) < 0.5


def isolation_forest(train: pd.DataFrame, predict: pd.DataFrame, seed: int = 42) -> np.ndarray:
    """Flag readings that are easy to separate from normal ones (published settings)."""
    model = make_pipeline(
        SimpleImputer(strategy="median"), StandardScaler(), PCA(n_components=0.99),
        IsolationForest(n_estimators=100, contamination=0.09, random_state=seed))
    return model.fit(train).predict(predict) == -1
