"""All loading (SeaweedFS) and storage (MLflow)."""
import io
import os

import boto3
import mlflow
import pandas as pd
from botocore.config import Config

s3Endpoint = os.getenv("S3_ENDPOINT", "http://localhost:8333")
s3AccessKey = os.getenv("S3_ACCESS_KEY", "setMaker")
s3SecretKey = os.getenv("S3_SECRET_KEY", "1234")
s3Bucket = os.getenv("S3_BUCKET", "datasets")
mlflowUri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")


#s3 connection config
def s3Client():
    pathStyle = Config(s3={"addressing_style": "path"})
    return boto3.client(
        "s3",
        endpoint_url=s3Endpoint,
        aws_access_key_id=s3AccessKey,
        aws_secret_access_key=s3SecretKey,
        region_name="us-east-1", #sometimes crach if not defined, since default are different apparently, have not investigated futher
        config=pathStyle,
    )


def getLatestSnapshot(s3) -> int: #highest snapshot nr
    paginator = s3.get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=s3Bucket, Prefix="features/")

    snapshotIds = []
    for page in pages:
        objects = page.get("Contents", [])
        for obj in objects:
            key = obj["Key"]
            if not key.endswith("/features.parquet"):
                continue #goes to top of loop without continue
            # "features/snapshot_id=3/features.parquet" -» 3
            afterEquals = key.split("snapshot_id=")[1]
            idText = afterEquals.split("/")[0]
            snapshotIds.append(int(idText))

    if not snapshotIds:
        raise RuntimeError(f"no features found in s3://{s3Bucket}/features/")
    return max(snapshotIds) #we just finds the highest number


def loadFeatures(s3, snapshotId: int) -> pd.DataFrame:
    # One row per tune_id, one column per feature.
    key = f"features/snapshot_id={snapshotId}/features.parquet"
    response = s3.get_object(Bucket=s3Bucket, Key=key)
    content = response["Body"].read()
    longTable = pd.read_parquet(io.BytesIO(content))
    wideTable = longTable.pivot(index="tune_id", columns="name", values="value") #we use pivot so err if same tune twise
    return wideTable


def loadPairs(s3, snapshotId: int) -> pd.DataFrame:
    """Observed consecutive pairs (the positives), written by the labeling job."""
    key = f"labels/snapshot_id={snapshotId}/pairs.parquet"
    response = s3.get_object(Bucket=s3Bucket, Key=key)
    content = response["Body"].read()
    return pd.read_parquet(io.BytesIO(content))


def logRun(model, snapshotId: int, results: dict, rowCounts: dict) -> str:
    """Stores the run in MLflow and registers the model as a new version of "setmaker"."""
    mlflow.set_tracking_uri(mlflowUri)
    mlflow.set_experiment("setmaker")

    with mlflow.start_run() as run:
        mlflow.log_param("snapshotId", snapshotId)
        mlflow.log_params(model.get_params())
        mlflow.log_params(rowCounts)
        mlflow.log_metrics(results)
        # the saved format only loads types listed as trusted; this one is part of our model
        treeType = "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor"
        mlflow.sklearn.log_model(
            model,
            name="model",
            registered_model_name="setmaker",
            skops_trusted_types=[treeType],
        )

    return run.info.run_id
