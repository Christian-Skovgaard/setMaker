# setMaker

Recommends which tune follows which in a set, using data from The Session.

Everything runs with `docker compose up --build`. The default env values work together.

## Pipeline
`weekly-pipeline` (Mondays 06:00, Prefect) runs, in order:
1. **ingest** — loads The Session data into Postgres (`raw.*`), tagged by `snapshot_id`.
2. **labeling** — builds consecutive-tune pairs from sets and recordings.
3. **features** — computes a numeric feature table per tune from its ABC.

Each step is its own container, started by the Prefect worker. A failed step stops the ones after it.

## Outputs (SeaweedFS bucket `features`, S3 API on `localhost:8333`)
| path | content |
|---|---|
| `labels/snapshot_id=<n>/pairs.parquet` | `from_tune_id, to_tune_id, n_sets, n_recordings, first_seen, snapshot_id` |
| `tunes/snapshot_id=<n>/features.parquet` | long format: `tune_id, name, value` |

Pivot the features for training: `df.pivot(index="tune_id", columns="name", values="value")`.

## Services
See `dockerComposeServices.md`. UIs: Prefect `localhost:4200`, SeaweedFS filer `localhost:8888`.

## Looking at the parquet files
DuckDB in DBeaver, with an S3 secret (`ENDPOINT 'localhost:8333'`, `URL_STYLE 'path'`, `USE_SSL false`, keys from `.env`). Create the secret as `PERSISTENT`, because DBeaver can use a separate session per editor.

## Per-folder docs
`ingest/`, `labeling/`, `featureEnginering/`, `orchestrator/deployment/`
