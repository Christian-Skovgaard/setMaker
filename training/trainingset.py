"""Splits the pairs and adds negatives."""
import numpy as np
import pandas as pd


def splitOccurrences(occurrences: pd.DataFrame, testShare: float = 0.2):
    """
    Out-of-time split. Set occurrences from the cutoff date on are the test window.
    Everything earlier is training, and so are all recordings, since they have no date.
    """
    isSet = occurrences.source == "set"
    setDates = occurrences.date[isSet].dropna()
    cutoff = setDates.quantile(1 - testShare, interpolation="lower")

    isTest = isSet & (occurrences.date >= cutoff)
    testOccurrences = occurrences[isTest]
    trainOccurrences = occurrences[~isTest]
    return trainOccurrences, testOccurrences, cutoff


def aggregatePairs(occurrences: pd.DataFrame) -> pd.DataFrame:
    """One row per pair, counting how often it occurs. Call it on one window at a time."""
    grouped = occurrences.groupby(["from_tune_id", "to_tune_id"])
    return grouped.size().reset_index(name="occurrences")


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
    allKnown: pairs that may not be sampled as negatives, one row per pair.
    For training that is the training window only, so nothing leaks from the future.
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
