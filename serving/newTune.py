"""Features for a tune that is not in the database. Nothing is stored."""
import re

import pandas as pd

# copied in from featureEnginering by the dockerfile, so both compute features the same way
from features import compute
from streamFactory import getStream

newTuneId = -1  # no real tune has a negative id
minimumNotes = 8  # fewer than this is most likely not a tune

# a header line like "K:Dmaj", a "%" comment or a blank line.
# "A:|" is excluded: that is the note A followed by a repeat sign
headerPattern = r"^\s*([A-Za-z]:(?!\|)|%|$)"


def tuneBody(abc: str) -> str:
    """The notes without the leading header lines (X:, T:, K: ...). Later key changes stay."""
    lines = abc.replace("\r\n", "\n").split("\n")
    for start, line in enumerate(lines):
        isHeader = re.match(headerPattern, line)
        if not isHeader:
            # the first line with notes: keep it and everything after it
            noteLines = lines[start:]
            return "\n".join(noteLines)
    return ""


def newTuneFeatures(abc: str, type_: str, meter: str, mode: str, columns: pd.Index) -> pd.DataFrame:
    """One row, same columns as the stored features. Raises ValueError on unusable input."""
    body = tuneBody(abc)

    # step 1: parse the ABC the same way the features job does
    try:
        parsedTune = getStream(id=newTuneId, ABC=body, meterRaw=meter, modeRaw=mode,
                               composer=None, name="new tune", type=type_, date=None)
    except Exception as error:  # music21 raises many different errors on bad ABC
        raise ValueError("could not read the ABC") from error

    # step 2: bad input can parse without an error, so count what came out
    notes = [note for note in parsedTune.recurse().notes if note.isNote]
    noteCount = len(notes)
    if noteCount < minimumNotes:
        raise ValueError(f"found {noteCount} notes, need at least {minimumNotes}")

    # step 3: compute the features, as name -> value
    featureRows = compute(newTuneId, parsedTune)
    values = {row["name"]: row["value"] for row in featureRows}

    # a missing feature would become NaN, which the model accepts without complaint
    computedNames = set(values)
    storedNames = set(columns)
    if computedNames != storedNames:
        raise RuntimeError("features differ from the stored ones, rerun the pipeline")

    # passing columns puts the values in the same order the model was trained on
    return pd.DataFrame([values], index=[newTuneId], columns=columns, dtype="float64")
