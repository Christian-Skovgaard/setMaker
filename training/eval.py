"""Ranks candidates and scores the model with hit@10."""
import numpy as np
import pandas as pd

from train import pairMatrix


def topTen(candidates: np.ndarray, scores: np.ndarray, fromTune) -> np.ndarray:
    """The ten highest scoring candidates, never the tune itself."""
    bestFirst = np.argsort(-scores, kind="stable")
    ranked = candidates[bestFirst]
    withoutSelf = ranked[ranked != fromTune]
    return withoutSelf[:10]


def evaluate(model, features, trainPairs, testPairs, sampleSize: int = 500) -> dict:
    """
    hit@10: how often the true next tune is among the top 10 suggestions.
    The popularity baseline suggests the most common next tunes in training every time.
    New pairs are test pairs that never occurred in the training window.
    """
    # candidates come from the training window only; a true tune outside them is a miss
    hasFeatures = trainPairs.to_tune_id.isin(features.index)
    candidates = np.unique(trainPairs.to_tune_id[hasFeatures].to_numpy())

    trainCounts = trainPairs.to_tune_id.value_counts()
    popularity = trainCounts.reindex(candidates, fill_value=0).to_numpy()

    # ranking every candidate is slow, so only a sample of the test pairs is scored
    fromHasFeatures = testPairs.from_tune_id.isin(features.index)
    toHasFeatures = testPairs.to_tune_id.isin(features.index)
    usablePairs = testPairs[fromHasFeatures & toHasFeatures]
    sampleCount = min(sampleSize, len(usablePairs))
    if sampleCount == 0:
        raise RuntimeError("no test pairs with features to evaluate on")
    sampledPairs = usablePairs.sample(sampleCount, random_state=42)

    seenInTraining = set(zip(trainPairs.from_tune_id, trainPairs.to_tune_id))
    modelHits = 0
    popularityHits = 0
    newPairs = 0
    newModelHits = 0
    newPopularityHits = 0
    for fromTune, trueTune in zip(sampledPairs.from_tune_id, sampledPairs.to_tune_id):
        candidatePairs = pd.DataFrame({"from_tune_id": fromTune, "to_tune_id": candidates})
        inputs = pairMatrix(candidatePairs, features)
        scores = model.predict_proba(inputs)[:, 1]

        modelHit = trueTune in topTen(candidates, scores, fromTune)
        popularityHit = trueTune in topTen(candidates, popularity, fromTune)
        modelHits += modelHit
        popularityHits += popularityHit

        if (fromTune, trueTune) not in seenInTraining:
            newPairs += 1
            newModelHits += modelHit
            newPopularityHits += popularityHit

    return {
        "hitAt10": float(modelHits / sampleCount),
        "popularityHitAt10": float(popularityHits / sampleCount),
        "evaluatedPairs": sampleCount,
        "newPairHitAt10": float(newModelHits / max(newPairs, 1)),
        "newPairPopularityHitAt10": float(newPopularityHits / max(newPairs, 1)),
        "newPairsEvaluated": newPairs,
        "candidateCount": len(candidates),
    }
