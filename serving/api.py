"""Serves the web page and the recommendations."""
from functools import lru_cache
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from db import loadFeatures, loadModel, loadNames, loadPairs, s3Client
from main import recommend
from newTune import newTuneFeatures, newTuneId

app = FastAPI()


# what the web page sends for a pasted tune; FastAPI answers 422 if a field does not fit
class NewTune(BaseModel):
    abc: str = Field(max_length=10_000)
    type: Literal["jig", "reel", "slip jig", "hornpipe", "polka", "slide", "waltz",
                  "barndance", "strathspey", "three-two", "mazurka", "march"]
    meter: Literal["4/4", "2/4", "3/4", "6/8", "9/8", "12/8", "3/2"]
    # key and scale in one word, like "Gmajor" or "F#dorian"
    mode: str = Field(pattern=r"^[A-G][#b]?(major|minor|dorian|mixolydian|lydian|phrygian|locrian)$")


@lru_cache(maxsize=1)
def loadResources():
    """Loaded on the first request, then kept. Restart the container to get a newer model."""
    model, snapshotId = loadModel()
    s3 = s3Client()
    features = loadFeatures(s3, snapshotId)
    pairs = loadPairs(s3, snapshotId)
    return model, snapshotId, features, pairs


def describeTunes(tuneIds: list[int], names: dict) -> list[dict]:
    """The list the web page shows: each tune's id and name, best first."""
    tunes = []
    for tuneId in tuneIds:
        name = names.get(tuneId, "unknown name")
        tunes.append({"tuneId": tuneId, "name": name})
    return tunes


@app.get("/recommend/{tuneId}")
def getRecommendations(tuneId: int):
    """Suggestions for a tune that is already on The Session."""
    model, snapshotId, features, pairs = loadResources()
    isKnownTune = tuneId in features.index
    if not isKnownTune:
        raise HTTPException(status_code=404, detail=f"tune {tuneId} is unknown or has no features")

    suggestions = recommend(tuneId, model, features, pairs)
    suggestedIds = [int(suggestion) for suggestion in suggestions]

    # one lookup for the chosen tune and all the suggestions
    idsToName = [tuneId] + suggestedIds
    names = loadNames(idsToName, snapshotId)

    chosenName = names.get(tuneId, "unknown name")
    tunes = describeTunes(suggestedIds, names)
    return {"name": chosenName, "recommendations": tunes}


@app.post("/recommend")
def getRecommendationsForNewTune(tune: NewTune):
    """Suggestions for a pasted tune. Nothing about it is saved."""
    model, snapshotId, features, pairs = loadResources()
    try:
        newRow = newTuneFeatures(tune.abc, tune.type, tune.meter, tune.mode, features.columns)
    except ValueError as error:
        # the message is shown on the web page
        raise HTTPException(status_code=422, detail=str(error))

    # concat makes a copy, so the cached features are not changed
    featuresWithNewTune = pd.concat([features, newRow])

    # from here on the pasted tune is scored like any other tune
    suggestions = recommend(newTuneId, model, featuresWithNewTune, pairs)
    suggestedIds = [int(suggestion) for suggestion in suggestions]
    names = loadNames(suggestedIds, snapshotId)

    tunes = describeTunes(suggestedIds, names)
    return {"name": "your tune", "recommendations": tunes}


# last, so it does not take over the routes above
app.mount("/", StaticFiles(directory="webUI", html=True))
