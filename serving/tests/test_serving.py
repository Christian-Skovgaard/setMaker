import numpy as np
import pandas as pd
import pytest

from main import recommend
from newTune import newTuneFeatures, tuneBody


# Header lines in pasted ABC are removed and the notes are kept
def test_header_lines_are_stripped():
    assert tuneBody("X:1\nK:Dmaj\n|:DEF:|") == "|:DEF:|"


# Empty input gives an error, not recommendations
def test_empty_tune_is_rejected():
    with pytest.raises(ValueError):
        newTuneFeatures("", "reel", "4/4", "Dmajor", pd.Index([]))


# The chosen tune is left out of its own suggestions
def test_a_tune_is_never_recommended_after_itself():
    class FakeModel:
        # Gives every candidate the same score
        def predict_proba(self, inputs):
            return np.ones((len(inputs), 2))

    features = pd.DataFrame({"a": [0.0, 1.0, 2.0]}, index=[1, 2, 3])
    pairs = pd.DataFrame({"from_tune_id": [2, 3, 1], "to_tune_id": [1, 2, 3]})

    assert list(recommend(1, FakeModel(), features, pairs)) == [2, 3]
