# featureEnginering

Turns each tune's ABC into numeric features.

**Flow:** `main.py` loads the lowest `setting_id` per tune for the latest snapshot → `streamFactory.getStream` cleans the ABC and parses it with music21 → `features.compute` runs every registered feature → rows are written to `s3://datasets/features/snapshot_id=<n>/features.parquet`.

**Output** is long format: one row per `(tune_id, name, value)`, `value` always a float.
- Categories are one-hot with a fixed list (`METERS`, `TYPES` in `features.py`). Every column is always written, with 0.0 for "no".
- Vectors are flattened (`pc_hist_0` … `pc_hist_11`).
- A feature that fails for a tune is left out, and shows up as NaN after the pivot.

**Add a feature** in `features.py`:
```python
@feature
def my_feature(s):          # s = music21 stream
    return [Feature("my_feature", 1.0)]
```

**Notes**
- `clean_abc()` fixes data quirks: bow marks, quoted chord text, a stray postfix sharp (`f^` → `^f`), `^ f` → `^f`, and ABC decorations (`J`, `T`/`TR`, `H`, `!slide!`, ...), which music21 would otherwise turn into bogus C notes.
- A tune that can't be parsed is skipped and printed (about 32 of 23,209 in snapshot 1, mostly unclosed `[`).
- Parsing takes about 14 minutes for all tunes, single process.
- Run locally with `uv run main.py`. In Docker, `flow.py` (`features-flow`) is registered by `deploy.py`.
