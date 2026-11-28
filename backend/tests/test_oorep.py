"""Tests for the OOREP dump converter on a tiny hand-written dump."""

import gzip
import json
from pathlib import Path

import pytest

from app.importers.loader import load_dataset
from app.importers.oorep import (
    build_grades,
    build_rubric_paths,
    convert_blocks,
    convert_dump,
    drop_duplicate_rubrics,
    heading_matches_remedy,
    ordered_sections,
    read_copy_blocks,
    spot_check_text,
    unescape_copy_field,
)
from app.importers.parsing import DataFormatError
from app.models import MateriaMedicaSection, Remedy, Rubric, RubricRemedy

NULL = "\\N"


def copy_block(table: str, columns: str, rows: list[list[str]]) -> list[str]:
    return [
        f"COPY public.{table} ({columns}) FROM stdin;",
        *("\t".join(r) for r in rows),
        "\\.",
        "",
    ]


def fake_dump() -> str:
    lines = [
        "-- a comment that must be ignored",
        "CREATE TABLE public.remedy (id integer);",
        *copy_block("chapter", "abbrev, id, textt", [["publicum", "1", "Head"]]),
        *copy_block(
            "remedy",
            "id, nameabbrev, namelong, namealt",
            [
                ["1", "Bell.", "Belladonna", NULL],
                ["2", "Bry.", "Bryonia Alba", NULL],
                ["3", "Apis", "Apis Mellifera", NULL],
                ["4", "Cadm-br.", "Cadmium Bromatum", NULL],
                ["5", "Unused.", "Never Used", NULL],
            ],
        ),
        *copy_block(
            "rubric",
            "abbrev, id, mother, ismother, chapterid, fullpath, path, textt",
            [
                ["publicum", "10", "-1", "t", "1", "Head", "Head", NULL],
                ["publicum", "11", "10", "t", "1", "Head, pain", "pain", NULL],
                [
                    "publicum",
                    "12",
                    "11",
                    "f",
                    "1",
                    "Head, pain, blows, as from",
                    "blows, as from",
                    NULL,
                ],
                ["publicum", "13", "11", "f", "1", "Head, pain, ", "", NULL],
                ["kent-de", "10", "-1", "t", "1", "Kopf", "Kopf", NULL],
            ],
        ),
        *copy_block(
            "rubricremedy",
            "abbrev, rubricid, remedyid, weight, chapterid",
            [
                ["publicum", "11", "1", "3", "1"],
                ["publicum", "11", "2", "1", "1"],
                ["publicum", "12", "2", "2", "1"],
                ["publicum", "13", "1", "1", "1"],
                ["kent-de", "10", "1", "3", "1"],
            ],
        ),
        *copy_block(
            "mminfo",
            "id, abbrev, lang, fulltitle, authorlastname, authorfirstname, publisher, yearr, "
            "license, access, displaytitle",
            [
                [
                    "20",
                    "boericke",
                    "en",
                    "Pocket manual",
                    "Boericke",
                    "William",
                    "x",
                    "1906",
                    NULL,
                    "Public",
                    "Pocket Manual",
                ]
            ],
        ),
        *copy_block(
            "mmchapter",
            "id, mminfo_id, heading, remedy_id",
            [
                ["100", "20", "BELLADONNA", "1"],
                ["101", "20", "APIS MELLIFICA", "3"],
                ["102", "20", "RADIUM BROMATUM", "4"],
            ],
        ),
        *copy_block(
            "mmsection",
            "id, mmchapter_id, depth, parent_sec_id, succ_sec_id, heading, content",
            [
                ["1002", "100", "2", "1000", NULL, "Head", "*Throbbing* pain.\\n"],
                ["1000", "100", "1", NULL, NULL, "BELLADONNA", "Deadly Nightshade\\nIntro."],
                ["1001", "100", "2", "1000", "1002", "Mind", "Wild\\tdelirium."],
                ["1010", "101", "1", NULL, NULL, "APIS MELLIFICA", "Honey-bee."],
                ["1020", "102", "1", NULL, NULL, "RADIUM BROMATUM", "Wrong link."],
            ],
        ),
    ]
    return "\n".join(lines)


@pytest.fixture
def blocks():
    return read_copy_blocks(fake_dump().splitlines())


class TestCopyParsing:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [("a\\nb", "a\nb"), ("a\\tb", "a\tb"), ("back\\\\slash", "back\\slash"), (NULL, None)],
    )
    def test_unescape(self, raw, expected):
        assert unescape_copy_field(raw) == expected

    def test_reads_only_wanted_tables_by_column_name(self, blocks):
        assert blocks["remedy"][0] == {
            "id": "1",
            "nameabbrev": "Bell.",
            "namelong": "Belladonna",
            "namealt": None,
        }

    def test_missing_table(self):
        with pytest.raises(DataFormatError, match="missing tables"):
            read_copy_blocks(copy_block("remedy", "id", [["1"]]), ["remedy", "rubric"])

    def test_wrong_field_count(self):
        with pytest.raises(DataFormatError, match="expected 2 fields"):
            read_copy_blocks(copy_block("remedy", "id, x", [["1"]]), ["remedy"])


class TestRubricPaths:
    def test_levels_follow_mother_links_not_commas(self, blocks):
        paths, malformed = build_rubric_paths(
            [r for r in blocks["rubric"] if r["abbrev"] == "publicum"]
        )
        assert paths["11"] == ("HEAD", "pain")
        assert paths["12"] == ("HEAD", "pain > blows, as from")
        assert "10" not in paths  # chapter root is not a rubric
        assert malformed == ["'Head, pain, ' (id 13)"]

    def test_broken_mother_link(self):
        rubrics = [{"id": "5", "mother": "99", "path": "x", "fullpath": "x"}]
        with pytest.raises(DataFormatError, match="broken mother link"):
            build_rubric_paths(rubrics)


class TestMateriaMedica:
    def test_heading_match_uses_name_and_alt_names(self):
        remedy = {"namelong": "Cancer Fluviatilis", "namealt": '{"Astacus Fluviatilis",Crab}'}
        assert heading_matches_remedy("ASTACUS FLUVIATILIS", remedy)
        assert heading_matches_remedy("CANCER FLUVIATILIS -- CRAYFISH", remedy)
        assert not heading_matches_remedy("RADIUM BROMATUM", remedy)

    def test_section_order_follows_successor_chain(self, blocks):
        sections = [s for s in blocks["mmsection"] if s["mmchapter_id"] == "100"]
        assert [s["heading"] for s in ordered_sections(sections)] == ["BELLADONNA", "Mind", "Head"]

    def test_broken_section_chain(self):
        sections = [
            {"id": "1", "depth": "1", "succ_sec_id": None},
            {"id": "2", "depth": "2", "succ_sec_id": "3"},
            {"id": "3", "depth": "2", "succ_sec_id": "2"},
        ]
        with pytest.raises(DataFormatError, match="broken section order"):
            ordered_sections(sections)


class TestConvert:
    def test_publicum_only_and_wrong_links_left_out(self, blocks):
        result = convert_blocks(blocks)
        assert result.grades == [
            ("HEAD", "pain", "Bell.", 3),
            ("HEAD", "pain", "Bry.", 1),
            ("HEAD", "pain > blows, as from", "Bry.", 2),
        ]
        assert result.skipped_grades == 1
        assert [m["abbrev"] for m in result.materia_medica] == ["Bell.", "Apis"]
        assert result.excluded_mm == ["'RADIUM BROMATUM' was linked to Cadm-br. (Cadmium Bromatum)"]
        # Only remedies used somewhere are kept; sorted by name.
        assert result.remedies == [
            ("Apis", "Apis Mellifera"),
            ("Bell.", "Belladonna"),
            ("Bry.", "Bryonia Alba"),
        ]
        bell = result.materia_medica[0]["sections"]
        assert bell[1] == {"heading": "Mind", "body": "Wild\tdelirium."}
        assert bell[2]["body"] == "*Throbbing* pain."

    def test_duplicate_remedy_in_rubric(self):
        paths = {"1": ("HEAD", "pain")}
        rows = [
            {"rubricid": "1", "remedyid": "a", "weight": "2"},
            {"rubricid": "1", "remedyid": "a", "weight": "2"},
            {"rubricid": "1", "remedyid": "b", "weight": "1"},
            {"rubricid": "1", "remedyid": "b", "weight": "3"},
            {"rubricid": "9", "remedyid": "a", "weight": "1"},
        ]
        grades, conflicts, skipped = build_grades(rows, paths, {"a": "A.", "b": "B."})
        assert grades == [("HEAD", "pain", "A.", 2)]
        assert conflicts == ["HEAD > pain: B. has grades [1, 3]"]
        assert skipped == 1

    def test_duplicate_rubric_with_dangling_level_is_left_out(self):
        grades = [
            ("MIND", "fear > death", "Acon.", 3),
            ("MIND", "fear > death", "Ars.", 2),
            ("MIND", "fear > death > of", "Acon.", 3),
            ("MIND", "fear > death > of", "Ars.", 2),
            ("MIND", "fear > death > of > alone, when", "Ars.", 1),
        ]
        kept, dropped = drop_duplicate_rubrics(grades)
        assert dropped == ["MIND > fear > death > of"]
        assert kept == [grades[0], grades[1], grades[4]]

    @pytest.mark.parametrize(
        "child",
        [
            [("Acon.", 3), ("Ars.", 1)],  # one grade differs
            [("Acon.", 3)],  # one remedy missing
            [("Acon.", 3), ("Ars.", 2), ("Bell.", 1)],  # one remedy extra
        ],
    )
    def test_rubric_kept_when_any_remedy_or_grade_differs(self, child):
        parent = [("MIND", "fear > death", "Acon.", 3), ("MIND", "fear > death", "Ars.", 2)]
        grades = parent + [("MIND", "fear > death > of", a, g) for a, g in child]
        assert drop_duplicate_rubrics(grades) == (grades, [])

    @pytest.mark.parametrize(
        "grades",
        [
            [("HEAD", "pain", "Bell.", 3), ("HEAD", "pain > infant", "Bell.", 3)],  # not a word
            [("HEAD", "pain > in", "Bell.", 3)],  # no parent rubric
            [("HEAD", "pain", "Bell.", 3), ("CHEST", "pain > in", "Bell.", 3)],  # other chapter
            [("HEAD", "in", "Bell.", 3)],  # top level: parent is the chapter
        ],
    )
    def test_kept_without_exact_dangling_level_and_parent(self, grades):
        assert drop_duplicate_rubrics(grades) == (grades, [])

    def test_spot_check_text(self):
        grades = [("HEAD", "pain", "Bry.", 1), ("HEAD", "pain", "Bell.", 3)]
        text = spot_check_text(grades, ["HEAD > pain", "HEAD > missing"])
        assert "  Grade 3 (bold): Bell." in text
        assert "  Grade 1 (plain): Bry." in text
        assert "(not found in this repertory)" in text

    def test_dump_to_dataset_loads(self, tmp_path: Path, session_factory):
        dump = tmp_path / "oorep.sql.gz"
        with gzip.open(dump, "wt", encoding="utf-8") as f:
            f.write(fake_dump())
        out = tmp_path / "real"
        convert_dump(dump, out)

        assert json.loads((out / "dataset.json").read_text(encoding="utf-8"))["is_sample"] is False
        assert "RADIUM BROMATUM" in (out / "conversion_report.txt").read_text(encoding="utf-8")
        with session_factory() as s:
            summary = load_dataset(s, out / "dataset.json")
        assert (summary.remedies, summary.rubrics, summary.grades) == (3, 2, 3)
        with session_factory() as s:
            assert s.query(Remedy).count() == 3
            assert (
                s.query(Rubric).filter(Rubric.path == "HEAD > pain > blows, as from").count() == 1
            )
            assert s.query(RubricRemedy).count() == 3
            assert s.query(MateriaMedicaSection).count() == 4
