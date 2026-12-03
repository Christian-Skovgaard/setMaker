"""
Scoring. pairMatrix and topTen are copies from training/train.py and training/eval.py.
pairMatrix must stay identical to the one in training, else the model gets wrong inputs.
"""
import numpy as np
import pandas as pd


def pairMatrix(pairSet: pd.DataFrame, features: pd.DataFrame) -> np.ndarray:
    """One row per pair: first tune's features, second tune's, and their difference."""
    fromFeatures = features.loc[pairSet.from_tune_id].to_numpy(dtype="float32")
    toFeatures = features.loc[pairSet.to_tune_id].to_numpy(dtype="float32")
    difference = np.abs(fromFeatures - toFeatures)
    return np.hstack([fromFeatures, toFeatures, difference])


def topTen(candidates: np.ndarray, scores: np.ndarray, fromTune) -> np.ndarray:
    """The ten highest scoring candidates, never the tune itself."""
    bestFirst = np.argsort(-scores, kind="stable")
    ranked = candidates[bestFirst]
    withoutSelf = ranked[ranked != fromTune]
    return withoutSelf[:10]
