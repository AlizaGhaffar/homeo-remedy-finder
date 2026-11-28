"""The Vercel deployment opens the bundled database read-only."""

import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db import make_engine


def test_read_only_url_reads_but_never_writes(tmp_path: Path) -> None:
    db = tmp_path / "ro.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE t (x INTEGER)")
        conn.execute("INSERT INTO t VALUES (1)")
    engine = make_engine(f"sqlite:///file:{db.as_posix()}?mode=ro&immutable=1&uri=true")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT x FROM t")).scalar_one() == 1
        with pytest.raises(OperationalError):
            conn.execute(text("INSERT INTO t VALUES (2)"))
    engine.dispose()
