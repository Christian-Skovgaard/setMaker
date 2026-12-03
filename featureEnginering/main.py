import io
import os
import re #regex
from itertools import groupby
import boto3
import pandas as pd
import psycopg
from botocore.config import Config
from features import compute
from streamFactory import getStream
from datetime import datetime

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "rawData"),
    "user": os.getenv("DB_USER", "setMaker"),
    "password": os.getenv("DB_PASSWORD", "1234"),
}

S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://localhost:8333")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "setMaker")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "1234")
S3_BUCKET = os.getenv("S3_BUCKET", "datasets")

def parse_tune(tune_id, settings):
    """
    The first setting that parses.
    settings: rows of (name, type, meter, mode, abc, date, composer). Returns None if none parse.
    """
    error = None
    for name, type_, meter, mode, abc, date, composer in settings:
        try:
            return getStream(
                id=tune_id,
                name=name,
                type=type_,
                meterRaw=meter,
                modeRaw=mode,
                ABC=abc,
                date=date,
                composer=composer,
            )
        except Exception as e:  # one unparseable setting shouldn't stop the run
            error = e
    print(f"skip tune {tune_id}: {type(error).__name__}: {str(error)[:80]}")
    return None


def load_tunes():
    """One stream per tune_id -> ([(tune_id, music21 stream)], snapshot_id, skipped)."""
    tunes = []
    skipped = []
    with psycopg.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT max(snapshot_id) FROM raw.snapshot;")
            snapshot_id = cur.fetchone()[0]

            cur.execute(
                """
                SELECT tune_id, name, type, meter, mode, abc, date, composer
                FROM raw.tunes
                WHERE snapshot_id = %s
                ORDER BY tune_id, setting_id;
                """,
                (snapshot_id,),
            )

            # rows are ordered, so all settings of a tune come together
            for tune_id, rows in groupby(cur.fetchall(), key=lambda row: row[0]):
                s = parse_tune(tune_id, [row[1:] for row in rows])
                if s is None:
                    skipped.append(tune_id)
                    continue
                tunes.append((tune_id, s))
    return tunes, snapshot_id, skipped


def store(rows: list[dict], snapshot_id: int) -> str:
    """Long format (tune_id, name, value) -> parquet in the features bucket."""
    df = pd.DataFrame(rows)
    s3 = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        region_name="us-east-1",
        config=Config(s3={"addressing_style": "path"}),
    )
    key = f"features/snapshot_id={snapshot_id}/features.parquet"
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    s3.put_object(Bucket=S3_BUCKET, Key=key, Body=buf.getvalue())
    return f"s3://{S3_BUCKET}/{key}"


def main():
    tunes, snapshot_id, skipped = load_tunes()
    rows = []
    for tune_id, s in tunes:
        rows += compute(tune_id, s)
    print(f"{len(tunes)} tunes, {len(rows)} feature rows, {len(skipped)} skipped")
    print("uploaded", store(rows, snapshot_id))


if __name__ == "__main__":
    main()

