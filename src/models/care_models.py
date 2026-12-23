"""Fault detectors. Each takes (train, predict) sensor tables and returns flags."""

import numpy as np
import pandas as pd


def flag_nothing(train: pd.DataFrame, predict: pd.DataFrame) -> np.ndarray:
    return np.zeros(len(predict), dtype=bool)


def flag_everything(train: pd.DataFrame, predict: pd.DataFrame) -> np.ndarray:
    return np.ones(len(predict), dtype=bool)


def coin_flip(train: pd.DataFrame, predict: pd.DataFrame) -> np.ndarray:
    return np.random.default_rng(len(train)).random(len(predict)) < 0.5
