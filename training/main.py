"""Runs the training steps in order."""
import pandas as pd

from db import getLatestSnapshot, loadFeatures, loadPairs, logRun, s3Client
from eval import evaluate
from train import trainModel
from trainingset import aggregatePairs, buildSet, splitOccurrences


def main(snapshotId: int | None = None):
    s3 = s3Client()
    if snapshotId is None:
        snapshotId = getLatestSnapshot(s3)

    # load features
    features = loadFeatures(s3, snapshotId)
    tuneCount, featureCount = features.shape
    print(f"snapshot {snapshotId}: {tuneCount} tunes, {featureCount} features")
    print(features.head())

    # split for training and trial on time, then aggregate inside each window
    occurrences = loadPairs(s3, snapshotId)
    trainOccurrences, testOccurrences, cutoff = splitOccurrences(occurrences)
    trainPairs = aggregatePairs(trainOccurrences)
    testPairs = aggregatePairs(testOccurrences)  # pairs also seen in training stay in
    print(f"test window starts {cutoff}")

    # build set with negatives also
    trainSet = buildSet(trainPairs, features, allKnown=trainPairs)
    bothWindows = pd.concat([trainPairs, testPairs])
    allPairs = bothWindows.drop_duplicates(subset=["from_tune_id", "to_tune_id"])
    testSet = buildSet(testPairs, features, allKnown=allPairs, seed=43)
    print(f"train: {len(trainSet)} rows from {len(trainPairs)} pairs")
    print(f"test: {len(testSet)} rows from {len(testPairs)} pairs")

    # put a model on it
    model = trainModel(trainSet, features)
    print(f"model trained in {model.n_iter_} boosting rounds")

    # evaluate
    results = evaluate(model, features, trainPairs, testPairs)
    print(f"ranked {results['candidateCount']} candidates for {results['evaluatedPairs']} test pairs")
    print(f"hit@10 model:      {results['hitAt10']:.3f}")
    print(f"hit@10 popularity: {results['popularityHitAt10']:.3f}")

    newCount = results["newPairsEvaluated"]
    print(f"new pairs only ({newCount}): model {results['newPairHitAt10']:.3f}, "
          f"popularity {results['newPairPopularityHitAt10']:.3f}")

    # put in storage (MLflow keeps metadata in postgres and the model in s3)
    rowCounts = {
        "cutoffDate": str(cutoff),
        "trainOccurrences": len(trainOccurrences),
        "testOccurrences": len(testOccurrences),
        "trainRows": len(trainSet),
        "testPairs": len(testPairs),
    }
    runId = logRun(model, snapshotId, results, rowCounts)
    print(f"logged MLflow run {runId}")


if __name__ == "__main__":
    main()
