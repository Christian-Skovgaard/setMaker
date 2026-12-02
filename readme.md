# setMaker

Recommends which tune follows which in a set, using data from The Session.

Everything runs with `docker compose up`. The default env values work together.

## Pipeline
weekly-pipeline runs via Prefect, in order:
1. **ingest** — loads The Session data into Postgres (`raw.*`), tagged by `snapshot_id`.
2. **labeling** — builds consecutive-tune pairs from sets and recordings.
3. **features** — computes a numeric feature table per tune from its ABC.

Each step is its own container, started by the Prefect worker. A failed step stops the ones after it.