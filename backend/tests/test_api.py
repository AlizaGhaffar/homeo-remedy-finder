"""End-to-end API tests on a temporary SQLite DB with the SAMPLE dataset."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import get_db
from app.importers.loader import SAMPLE_MANIFEST, load_dataset
from app.main import create_app
from app.models import Rubric, RubricRemedy


@pytest.fixture
def client(session_factory) -> Iterator[TestClient]:
    with session_factory() as s:
        load_dataset(s, SAMPLE_MANIFEST)
    app = create_app()

    def _db():
        with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = _db
    with TestClient(app) as c:
        yield c


def rubric_id(session_factory, path: str) -> int:
    with session_factory() as s:
        return s.scalars(select(Rubric.id).where(Rubric.path == path)).one()


class TestNoLogin:
    """The app is local-only and single-user: every route works without a login."""

    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("get", "/api/rubrics/search?q=head"),
            ("post", "/api/repertorize"),
            ("get", "/api/remedies/1"),
            ("get", "/api/remedies/search?q=alpha"),
            ("get", "/api/dataset"),
        ],
    )
    def test_routes_open_without_login(self, client, method, path):
        kwargs = {"json": {"rubrics": []}} if method == "post" else {}
        assert getattr(client, method)(path, **kwargs).status_code == 200

    @pytest.mark.parametrize("path", ["/api/auth/login", "/api/auth/logout", "/api/auth/me"])
    def test_auth_routes_removed(self, client, path):
        assert client.post(path).status_code == 404


class TestSearch:
    def parts(self, client, q: str) -> list[dict]:
        r = client.get("/api/rubrics/search", params={"q": q})
        assert r.status_code == 200
        return r.json()["parts"]

    def paths(self, part: dict) -> list[str]:
        return [h["path"] for h in part["rubrics"]]

    def test_all_words_match_only_full_matches(self, client):
        [part] = self.parts(client, "head pain morning")
        assert part["all_words_matched"] is True
        assert self.paths(part) == ["HEAD > Pain > morning"]

    def test_case_insensitive_and_general_first(self, client):
        [part] = self.parts(client, "NAUSEA")
        assert self.paths(part) == ["STOMACH > Nausea", "STOMACH > Nausea > morning"]

    def test_closest_matches_when_no_rubric_has_every_word(self, client):
        [part] = self.parts(client, "nausea pain")
        assert part["all_words_matched"] is False
        assert "STOMACH > Nausea" in self.paths(part)
        assert "HEAD > Pain" in self.paths(part)

    def test_sentence_in_roman_urdu_is_split_and_translated(self, client):
        first, second = self.parts(client, "mujhe sar dard hai aur neend nahi aati")
        assert (first["text"], first["words"]) == ("mujhe sar dard hai", ["head", "pain"])
        assert self.paths(first)[0] == "HEAD > Pain"
        assert second["words"] == ["sleeplessness"]
        assert self.paths(second)[0] == "SLEEP > Sleeplessness"

    def test_unknown_words_reported_and_left_out(self, client):
        [part] = self.parts(client, "head zzzz")
        assert part["unknown_words"] == ["zzzz"]
        assert part["all_words_matched"] is True
        assert "HEAD > Pain" in self.paths(part)

    def test_remedy_count(self, client, session_factory):
        hit = self.parts(client, "head pain morning")[0]["rubrics"][0]
        with session_factory() as s:
            expected = len(
                s.scalars(select(RubricRemedy).where(RubricRemedy.rubric_id == hit["id"])).all()
            )
        assert hit["remedy_count"] == expected

    @pytest.mark.parametrize("q", ["", "   ", ">", "%", "ko hai"])
    def test_nothing_to_search(self, client, q):
        assert [p["rubrics"] for p in self.parts(client, q)] in ([], [[]])

    def test_no_match(self, client):
        [part] = self.parts(client, "zzzz")
        assert part["unknown_words"] == ["zzzz"]
        assert part["rubrics"] == []


class TestRemedySearch:
    def search(self, client, q: str) -> list[dict]:
        return client.get("/api/remedies/search", params={"q": q}).json()

    def test_by_name_case_insensitive(self, client):
        hits = self.search(client, "ALPHA")
        assert [h["name"] for h in hits] == ["SAMPLE Remedy Alpha"]
        assert set(hits[0]) == {"id", "abbrev", "name"}

    def test_by_abbreviation(self, client):
        assert [h["abbrev"] for h in self.search(client, "smp-bet")] == ["Smp-bet."]

    def test_all_words_must_match(self, client):
        assert [h["name"] for h in self.search(client, "remedy gamma")] == ["SAMPLE Remedy Gamma"]

    def test_sorted_by_name(self, client):
        names = [h["name"] for h in self.search(client, "sample")]
        assert len(names) > 1
        assert names == sorted(names, key=str.lower)

    def test_found_remedy_opens_detail(self, client):
        remedy_id = self.search(client, "alpha")[0]["id"]
        assert client.get(f"/api/remedies/{remedy_id}").json()["name"] == "SAMPLE Remedy Alpha"

    @pytest.mark.parametrize("q", ["", "   ", "%", "_", "zzzz"])
    def test_empty_or_no_match(self, client, q):
        assert self.search(client, q) == []


class TestRepertorize:
    def test_top_results_match_engine_rules(self, client, session_factory):
        ids = [
            rubric_id(session_factory, p)
            for p in ("HEAD > Pain", "MIND > Anxiety", "SLEEP > Sleeplessness")
        ]
        body = {
            "rubrics": [
                {"rubric_id": ids[0], "weight": 3},
                {"rubric_id": ids[1]},
                {"rubric_id": ids[2]},
            ]
        }
        data = client.post("/api/repertorize", json=body).json()
        assert data["selected_count"] == 3
        assert data["max_possible"] == 3 * 3 + 3 + 3
        results = data["results"]
        assert 0 < len(results) <= 8
        assert [r["rank"] for r in results] == list(range(1, len(results) + 1))
        keys = [(-r["score"], -r["coverage"], r["name"].lower()) for r in results]
        assert keys == sorted(keys)
        top = results[0]
        assert top["match_percent"] == round(top["score"] / data["max_possible"] * 100, 1)
        assert 1 <= top["stars"] <= 5

    def test_empty_selection(self, client):
        data = client.post("/api/repertorize", json={"rubrics": []}).json()
        assert data == {"results": [], "selected_count": 0, "max_possible": 0}

    @pytest.mark.parametrize("weight", [0, 4])
    def test_invalid_weight(self, client, weight):
        body = {"rubrics": [{"rubric_id": 1, "weight": weight}]}
        assert client.post("/api/repertorize", json=body).status_code == 422

    def test_duplicate_rubric(self, client):
        body = {"rubrics": [{"rubric_id": 1}, {"rubric_id": 1}]}
        assert client.post("/api/repertorize", json=body).status_code == 422

    def test_unknown_rubric(self, client):
        body = {"rubrics": [{"rubric_id": 99999}]}
        assert client.post("/api/repertorize", json=body).status_code == 422


class TestRemedyAndDataset:
    def test_remedy_detail(self, client):
        data = client.get("/api/remedies/1").json()
        assert data["name"].startswith("SAMPLE")
        assert data["sections"][0]["heading"]

    def test_remedy_not_found(self, client):
        assert client.get("/api/remedies/99999").status_code == 404

    def test_dataset_is_sample(self, client):
        assert client.get("/api/dataset").json()["is_sample"] is True
