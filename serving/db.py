"""All loading: the model from MLflow, data from SeaweedFS, tune names from Postgres."""
import io
import os

import boto3
import mlflow
import pandas as pd
import psycopg
from botocore.config import Config

dbConfig = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "rawData"),
    "user": os.getenv("DB_USER", "setMaker"),
    "password": os.getenv("DB_PASSWORD", "1234"),
}

s3Endpoint = os.getenv("S3_ENDPOINT", "http://localhost:8333")
s3AccessKey = os.getenv("S3_ACCESS_KEY", "setMaker")
s3SecretKey = os.getenv("S3_SECRET_KEY", "1234")
s3Bucket = os.getenv("S3_BUCKET", "datasets")
mlflowUri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
modelName = "setmaker"


def loadModel():
    """The newest registered model, and the snapshot it was trained on."""
    mlflow.set_tracking_uri(mlflowUri)
    client = mlflow.MlflowClient()

    versions = client.search_model_versions(f"name='{modelName}'")
    if not versions:
        raise RuntimeError(f"no model named {modelName} in MLflow, run training first")
    # version numbers are text, so compare them as numbers ("10" is newer than "9")
    newest = max(versions, key=lambda version: int(version.version))

    model = mlflow.sklearn.load_model(f"models:/{modelName}/{newest.version}")
    # the features and pairs must come from the same snapshot the model was trained on
    trainingRun = client.get_run(newest.run_id)
    snapshotId = int(trainingRun.data.params["snapshotId"])
    return model, snapshotId


def s3Client():
    pathStyle = Config(s3={"addressing_style": "path"})
    return boto3.client(
        "s3",
        endpoint_url=s3Endpoint,
        aws_access_key_id=s3AccessKey,
        aws_secret_access_key=s3SecretKey,
        region_name="us-east-1",
        config=pathStyle,
    )


def readParquet(s3, key: str) -> pd.DataFrame:
    response = s3.get_object(Bucket=s3Bucket, Key=key)
    content = response["Body"].read()
    return pd.read_parquet(io.BytesIO(content))


def loadFeatures(s3, snapshotId: int) -> pd.DataFrame:
    """One row per tune_id, one column per feature."""
    key = f"features/snapshot_id={snapshotId}/features.parquet"
    longTable = readParquet(s3, key)  # one row per (tune, feature)
    wideTable = longTable.pivot(index="tune_id", columns="name", values="value")
    return wideTable


def loadPairs(s3, snapshotId: int) -> pd.DataFrame:
    """Tune pairs seen after each other, written by the labeling job."""
    key = f"labels/snapshot_id={snapshotId}/pairs.parquet"
    return readParquet(s3, key)


def loadNames(tuneIds: list[int], snapshotId: int) -> dict:
    """tune_id -> name. A tune has one row per setting, so one of them is picked."""
    query = """
        SELECT DISTINCT ON (tune_id) tune_id, name
        FROM raw.tunes
        WHERE snapshot_id = %s AND tune_id = ANY(%s)
        ORDER BY tune_id, setting_id;
    """
    with psycopg.connect(**dbConfig) as connection:
        rows = connection.execute(query, (snapshotId, tuneIds)).fetchall()
    return dict(rows)
