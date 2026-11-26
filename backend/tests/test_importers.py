"""Tests for dataset parsing and loading."""

import json
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.importers.loader import SAMPLE_MANIFEST, load_dataset
from app.importers.parsing import (
    DataFormatError,
    parse_materia_medica,
    parse_remedies,
    parse_rubrics,
)
from app.models import DatasetInfo, Remedy, Rubric, RubricRemedy

KNOWN = {"A.", "B."}


class TestParseRemedies:
    def test_ok(self):
        rows = parse_remedies("abbrev,name\nA.,Rem A\nB.,Rem B\n")
        assert [r.abbrev for r in rows] == ["A.", "B."]

    def test_bad_header(self):
        with pytest.raises(DataFormatError, match="header"):
            parse_remedies("abbr,name\nA.,Rem A\n")

    def test_duplicate(self):
        with pytest.raises(DataFormatError, match="duplicate"):
            parse_remedies("abbrev,name\nA.,X\nA.,Y\n")

    def test_empty_value(self):
        with pytest.raises(DataFormatError, match="empty"):
            parse_remedies("abbrev,name\nA.,\n")

    def test_utf8_bom_accepted(self):
        assert len(parse_remedies("﻿abbrev,name\nA.,Rem A\n")) == 1


class TestParseRubrics:
    HEADER = "chapter,rubric,remedy,grade\n"

    def test_groups_rows_into_rubrics(self):
        text = self.HEADER + "HEAD,Pain,A.,3\nHEAD,Pain,B.,1\nMIND,Anxiety,A.,2\n"
        entries = parse_rubrics(text, KNOWN)
        assert [(e.path, e.grades) for e in entries] == [
            ("HEAD > Pain", {"A.": 3, "B.": 1}),
            ("MIND > Anxiety", {"A.": 2}),
        ]

    @pytest.mark.parametrize("grade", ["0", "4", "x", "2.0"])
    def test_invalid_grade(self, grade):
        with pytest.raises(DataFormatError, match="grade"):
            parse_rubrics(self.HEADER + f"HEAD,Pain,A.,{grade}\n", KNOWN)

    def test_unknown_remedy(self):
        with pytest.raises(DataFormatError, match="unknown remedy"):
            parse_rubrics(self.HEADER + "HEAD,Pain,Z.,1\n", KNOWN)

    def test_duplicate_remedy_in_rubric(self):
        with pytest.raises(DataFormatError, match="duplicate"):
            parse_rubrics(self.HEADER + "HEAD,Pain,A.,1\nHEAD,Pain,A.,2\n", KNOWN)


class TestParseMateriaMedica:
    def test_ok(self):
        text = json.dumps(
            {"remedies": [{"abbrev": "A.", "sections": [{"heading": "H", "body": "B"}]}]}
        )
        assert parse_materia_medica(text, KNOWN) == {"A.": [("H", "B")]}

    def test_unknown_remedy(self):
        text = json.dumps({"remedies": [{"abbrev": "Z.", "sections": []}]})
        with pytest.raises(DataFormatError):
            parse_materia_medica(text, KNOWN)

    def test_missing_key(self):
        with pytest.raises(DataFormatError):
            parse_materia_medica(json.dumps({"remedies": [{"abbrev": "A."}]}), KNOWN)


class TestLoadDataset:
    def test_load_sample(self, session_factory):
        with session_factory() as s:
            summary = load_dataset(s, SAMPLE_MANIFEST)
        assert summary.is_sample is True
        with session_factory() as s:
            assert s.scalar(select(func.count()).select_from(Remedy)) == summary.remedies
            assert s.scalar(select(func.count()).select_from(Rubric)) == summary.rubrics
            assert s.scalar(select(func.count()).select_from(RubricRemedy)) == summary.grades
            info = s.scalars(select(DatasetInfo)).one()
            assert "SAMPLE" in info.name
            assert all(r.name.startswith("SAMPLE") for r in s.scalars(select(Remedy)))

    def test_reload_replaces_data(self, session_factory):
        for _ in range(2):
            with session_factory() as s:
                summary = load_dataset(s, SAMPLE_MANIFEST)
        with session_factory() as s:
            assert s.scalar(select(func.count()).select_from(Remedy)) == summary.remedies
            assert s.scalar(select(func.count()).select_from(DatasetInfo)) == 1

    def test_invalid_file_leaves_existing_data(self, session_factory, tmp_path: Path):
        with session_factory() as s:
            load_dataset(s, SAMPLE_MANIFEST)
        bad = tmp_path / "dataset.json"
        bad.write_text(
            json.dumps(
                {
                    "name": "bad",
                    "is_sample": False,
                    "remedies": "r.csv",
                    "kent_rubrics": "k.csv",
                    "materia_medica": "m.json",
                }
            )
        )
        (tmp_path / "r.csv").write_text("abbrev,name\nA.,Rem A\n")
        (tmp_path / "k.csv").write_text("chapter,rubric,remedy,grade\nHEAD,Pain,A.,9\n")
        (tmp_path / "m.json").write_text('{"remedies": []}')
        with session_factory() as s, pytest.raises(DataFormatError):
            load_dataset(s, bad)
        with session_factory() as s:
            assert s.scalars(select(DatasetInfo)).one().is_sample is True
