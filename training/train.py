"""Turns pairs into model inputs and fits the model."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier


def pairMatrix(pairSet: pd.DataFrame, features: pd.DataFrame) -> np.ndarray: #turns each pair into one row of numbers: the first tune's features, the second's, and the absolute difference between them.
    fromFeatures = features.loc[pairSet.from_tune_id].to_numpy(dtype="float32")
    toFeatures = features.loc[pairSet.to_tune_id].to_numpy(dtype="float32")
    difference = np.abs(fromFeatures - toFeatures)
    return np.hstack([fromFeatures, toFeatures, difference])


def trainModel(trainSet: pd.DataFrame, features: pd.DataFrame):
    """Learns to tell observed pairs (1) from sampled negatives (0)."""
    inputs = pairMatrix(trainSet, features)
    labels = trainSet.label.to_numpy()

    model = HistGradientBoostingClassifier(random_state=42)
    model.fit(inputs, labels)
    return model
