import pandas as pd

from trainingset import aggregatePairs, pickNegatives, splitOccurrences


# No set data from the test period leaks into training
def test_newest_sets_are_the_test_window():
    occurrences = pd.DataFrame({
        "source": ["set"] * 10 + ["recording"],
        "date": list(pd.date_range("2020-01-01", periods=10)) + [None],
    })
    train, test, cutoff = splitOccurrences(occurrences)

    assert (test.date >= cutoff).all()
    assert (train.date.dropna() < cutoff).all()
    assert "recording" in set(train.source)


# A pair seen twice becomes one row with a count of 2
def test_repeated_pairs_are_counted():
    occurrences = pd.DataFrame({"from_tune_id": [1, 1, 2], "to_tune_id": [2, 2, 3]})
    assert aggregatePairs(occurrences).occurrences.tolist() == [2, 1]


# A "wrong answer" example is never the tune itself or a real pair
def test_negatives_skip_itself_and_known_pairs():
    negatives = pickNegatives(1, [1, 2, 3, 3, 4], knownPairs={(1, 2)}, negativeCount=4)
    assert negatives == [3, 4]
