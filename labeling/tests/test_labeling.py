"""labeling/main.py with the database and S3 faked."""
from unittest.mock import MagicMock

import pandas as pd

import main


# With no pairs, no file is written to S3
def test_no_pairs_uploads_nothing(monkeypatch):
    upload = MagicMock()
    monkeypatch.setattr(main, "build_pairs", lambda: pd.DataFrame())
    monkeypatch.setattr(main, "upload", upload)
    main.main()
    upload.assert_not_called()


# The pairs file is stored under its snapshot id, where training looks for it
def test_pairs_are_uploaded_under_their_snapshot(monkeypatch):
    s3 = MagicMock()
    monkeypatch.setattr(main.boto3, "client", lambda *args, **kwargs: s3)
    pairs = pd.DataFrame({"from_tune_id": [1], "to_tune_id": [2], "snapshot_id": [3]})

    path = main.upload(pairs, 3)

    assert path.endswith("labels/snapshot_id=3/pairs.parquet")
    assert s3.put_object.call_args.kwargs["Key"] == "labels/snapshot_id=3/pairs.parquet"
