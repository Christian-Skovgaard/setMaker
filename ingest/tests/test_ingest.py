"""ingest/main.py with git and Postgres faked."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import main


# Sets up an empty data folder and fakes git and the database for the tests below
@pytest.fixture
def fake(tmp_path, monkeypatch):
    """An empty data repo, a fake git and a fake database cursor."""
    (tmp_path / ".git").mkdir()
    (tmp_path / "json").mkdir()
    for name in ["recordings", "tunes", "sets"]:
        (tmp_path / "json" / f"{name}.json").write_text("[]")
    monkeypatch.setenv("SESSIONDATAPARTH", str(tmp_path))

    git = MagicMock(return_value=SimpleNamespace(stdout="abc123\n"))
    monkeypatch.setattr(main.subprocess, "run", git)

    connect = MagicMock()
    monkeypatch.setattr(main.psycopg, "connect", connect)
    connection = connect.return_value.__enter__.return_value
    cursor = connection.cursor.return_value.__enter__.return_value
    return SimpleNamespace(git=git, cursor=cursor)


# An existing data folder is updated with git pull, not cloned again
def test_existing_repo_is_pulled(fake):
    main.main()
    assert fake.git.call_args_list[0].args[0] == ["git", "pull"]


# A commit that is already loaded is not inserted a second time
def test_known_commit_inserts_nothing(fake):
    fake.cursor.fetchone.return_value = (1,)
    main.main()
    assert fake.cursor.execute.call_count == 1  # only the lookup
    fake.cursor.executemany.assert_not_called()


# A new commit inserts recordings, tunes and sets
def test_new_commit_loads_three_tables(fake):
    fake.cursor.fetchone.side_effect = [None, (7,)]  # unknown commit, then the new id
    main.main()
    assert fake.cursor.executemany.call_count == 3
