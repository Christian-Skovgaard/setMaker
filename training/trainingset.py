"""Splits the pairs and adds negatives."""
import numpy as np
import pandas as pd


def splitPairs(pairs: pd.DataFrame, testShare: float = 0.2):
    """Newest dated pairs are the test set. Undated (recording only) pairs go to training."""
    datedPairs = pairs.dropna(subset=["first_seen"])
    oldestFirst = datedPairs.sort_values("first_seen", kind="stable")
    testSize = int(len(oldestFirst) * testShare)

    testPairs = oldestFirst.tail(testSize) #last X rows
    trainPairs = pairs.drop(testPairs.index)
    return trainPairs, testPairs


def candidateTunes(allKnown: pd.DataFrame, features: pd.DataFrame):
    """
    Tunes that can be drawn as a negative: those seen as a successor that have features.
    Returns the tunes and the probability of drawing each one.
    """
    hasFeatures = allKnown.to_tune_id.isin(features.index)
    successors = allKnown.to_tune_id[hasFeatures].to_numpy()
    candidates, counts = np.unique(successors, return_counts=True)

    # popular tunes are drawn more often, dampened by the 0.75
    dampened = counts**0.75
    probabilities = dampened / dampened.sum()
    return candidates, probabilities


def pickNegatives(fromTune, drawnTunes, knownPairs: set, negativeCount: int) -> list:
    """The first negativeCount drawn tunes that were never seen following fromTune."""
    uniqueTunes = dict.fromkeys(drawnTunes)  # removes repeats, keeps the order

    negatives = []
    for candidate in uniqueTunes:
        isSameTune = candidate == fromTune
        isKnownPair = (fromTune, candidate) in knownPairs
        if isSameTune or isKnownPair:
            continue
        negatives.append(candidate)

    return negatives[:negativeCount]


def buildSet(
    pairs: pd.DataFrame,
    features: pd.DataFrame,
    allKnown: pd.DataFrame,
    negativeCount: int = 4,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Positives from `pairs` (label 1), each with negativeCount negatives (label 0)
    that keep the first tune and swap the second.

    pairs: positives for this split.
    allKnown: every observed pair, from all splits, so none is sampled as a negative.
    """
    randomGenerator = np.random.default_rng(seed)
    knownPairs = set(zip(allKnown.from_tune_id, allKnown.to_tune_id))
    candidates, probabilities = candidateTunes(allKnown, features)

    # only pairs where both tunes have features can be used
    fromHasFeatures = pairs.from_tune_id.isin(features.index)
    toHasFeatures = pairs.to_tune_id.isin(features.index)
    usablePairs = pairs[fromHasFeatures & toHasFeatures]

    # drawing all at once is much faster than one draw per negative;
    # draw extra, because some draws are rejected
    drawsPerPair = negativeCount * 3
    drawShape = (len(usablePairs), drawsPerPair)
    allDraws = randomGenerator.choice(candidates, size=drawShape, p=probabilities)

    rows = []
    positivePairs = zip(usablePairs.from_tune_id, usablePairs.to_tune_id)
    for (fromTune, toTune), drawnTunes in zip(positivePairs, allDraws):
        rows.append((fromTune, toTune, 1))
        negatives = pickNegatives(fromTune, drawnTunes, knownPairs, negativeCount)
        for negative in negatives:
            rows.append((fromTune, negative, 0))

    # column names match pairs.parquet
    return pd.DataFrame(rows, columns=["from_tune_id", "to_tune_id", "label"])
