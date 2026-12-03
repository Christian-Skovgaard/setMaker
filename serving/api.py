"""Serves the web page and the recommendations."""
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from db import loadFeatures, loadModel, loadNames, loadPairs, s3Client
from main import recommend

app = FastAPI()


@lru_cache(maxsize=1)
def loadResources():
    """Loaded on the first request, then kept. Restart the container to get a newer model."""
    model, snapshotId = loadModel()
    s3 = s3Client()
    features = loadFeatures(s3, snapshotId)
    pairs = loadPairs(s3, snapshotId)
    return model, snapshotId, features, pairs


@app.get("/recommend/{tuneId}")
def getRecommendations(tuneId: int):
    model, snapshotId, features, pairs = loadResources()
    if tuneId not in features.index:
        raise HTTPException(status_code=404, detail=f"tune {tuneId} is unknown or has no features")

    suggestions = recommend(tuneId, model, features, pairs)
    suggestedIds = [int(suggestion) for suggestion in suggestions]
    names = loadNames([tuneId] + suggestedIds, snapshotId)

    tunes = []
    for suggestedId in suggestedIds:
        tunes.append({"tuneId": suggestedId, "name": names.get(suggestedId, "unknown name")})
    return {"name": names.get(tuneId, "unknown name"), "recommendations": tunes}


# last, so it does not take over the route above
app.mount("/", StaticFiles(directory="webUI", html=True))
