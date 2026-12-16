"""
Prints the ten best tunes to play after a given tune.
    uv run main.py <tune_id>
"""
import sys

import numpy as np
import pandas as pd

from db import loadFeatures, loadModel, loadNames, loadPairs, s3Client
from model import pairMatrix, topTen


def recommend(fromTune: int, model, features: pd.DataFrame, pairs: pd.DataFrame) -> np.ndarray:
    if fromTune not in features.index:
        raise ValueError(f"tune {fromTune} has no features")

    # candidates: tunes seen as a successor that have features
    hasFeatures = pairs.to_tune_id.isin(features.index)
    successors = pairs.to_tune_id[hasFeatures].to_numpy()
    candidates = np.unique(successors)  # each tune once

    candidatePairs = pd.DataFrame({"from_tune_id": fromTune, "to_tune_id": candidates})
    inputs = pairMatrix(candidatePairs, features)

    # one row per candidate: [chance it does not follow, chance it does]
    probabilities = model.predict_proba(inputs)
    scores = probabilities[:, 1]

    return topTen(candidates, scores, fromTune)


def main(fromTune: int):
    model, snapshotId = loadModel()
    s3 = s3Client()
    features = loadFeatures(s3, snapshotId)
    pairs = loadPairs(s3, snapshotId)

    suggestions = recommend(fromTune, model, features, pairs)

    tuneIds = [int(tuneId) for tuneId in suggestions]
    names = loadNames([fromTune] + tuneIds, snapshotId)

    print(f"after {names.get(fromTune, fromTune)}:")
    for rank, tuneId in enumerate(tuneIds, start=1):
        name = names.get(tuneId, "unknown name")
        print(f"{rank:2}. {name}  (thesession.org/tunes/{tuneId})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: uv run main.py <tune_id>")
    main(int(sys.argv[1]))
