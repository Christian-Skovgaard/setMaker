import pytest

from features import compute
from main import parse_tune
from streamFactory import clean_abc, getStream


# Chord names like "Am" are stripped, so they are not read as notes
def test_chord_symbols_are_removed():
    assert clean_abc('"Am"ABc "G"def') == "ABc def"


# Meter and type are marked correctly, and the pitch shares add up to 1
def test_features_of_a_simple_reel():
    s = getStream(id=1, ABC="DEFG ABcd|", meterRaw="4/4", modeRaw="Dmajor",
                  composer=None, name="x", type="reel", date=None)
    values = {row["name"]: row["value"] for row in compute(1, s)}

    assert values["meter_4/4"] == 1
    assert values["type_reel"] == 1
    assert sum(values[f"pc_hist_{i}"] for i in range(12)) == pytest.approx(1)


# A tune with an unreadable key returns None instead of stopping the run
def test_unparseable_tune_is_skipped():
    badSetting = ("x", "reel", "4/4", "not a key", "ABc", None, None)
    assert parse_tune(1, [badSetting]) is None
