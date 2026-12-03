"""Runs the training steps in order."""
from db import getLatestSnapshot, loadFeatures, loadPairs, logRun, s3Client
from eval import evaluate
from train import trainModel
from trainingset import buildSet, splitPairs


def main(snapshotId: int | None = None):
    s3 = s3Client()
    if snapshotId is None:
        snapshotId = getLatestSnapshot(s3)

    # load features
    features = loadFeatures(s3, snapshotId)
    tuneCount, featureCount = features.shape
    print(f"snapshot {snapshotId}: {tuneCount} tunes, {featureCount} features")
    print(features.head())

    # split for training and trial (before sampling, so test pairs stay out of training)
    pairs = loadPairs(s3, snapshotId)
    trainPairs, testPairs = splitPairs(pairs)

    # build set with negatives also
    trainSet = buildSet(trainPairs, features, allKnown=pairs)
    testSet = buildSet(testPairs, features, allKnown=pairs, seed=43)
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

    # put in storage (MLflow keeps metadata in postgres and the model in s3)
    rowCounts = {"trainRows": len(trainSet), "testPairs": len(testPairs)}
    runId = logRun(model, snapshotId, results, rowCounts)
    print(f"logged MLflow run {runId}")


if __name__ == "__main__":
    main()
