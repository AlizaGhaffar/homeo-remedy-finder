"""The committed openapi.json (source of frontend TS types) must match the code."""

import json
from pathlib import Path

from app.main import app

SNAPSHOT = Path(__file__).resolve().parents[1] / "openapi.json"


def test_openapi_snapshot_is_current():
    committed = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert committed == app.openapi(), (
        "openapi.json is stale: run `python -m app.export_openapi openapi.json` "
        "then `npm run gen:api` in frontend/"
    )
