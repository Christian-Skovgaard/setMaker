# labeling

Builds the training pairs. One SQL query over the latest `raw.snapshot`:
- A→B→C becomes A→B and B→C, from `raw.sets` and `raw.recordings`.
- Several versions of a tune in one position count once.
- A NULL `tune_id` in a recording breaks the chain.
- Pairs of a tune with itself are dropped.

Output: `s3://features/labels/snapshot_id=<n>/pairs.parquet`.
Columns: `from_tune_id, to_tune_id, n_sets, n_recordings, first_seen, snapshot_id`.

Run locally: `uv run main.py` (defaults point at localhost). In Docker: `flow.py` (`labeling-flow`), registered by `deploy.py`.

Not done yet: negative pairs (tunes never adjacent), and a time-based train/test split on `first_seen`.
