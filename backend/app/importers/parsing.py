"""Pure parsers/validators for dataset files (format: docs/DATA_FORMAT.md).

They take file text and return plain data, raising DataFormatError with the
line number on any problem. Nothing is guessed: bad rows are rejected.
"""

import csv
import io
import json
from dataclasses import dataclass, field

PATH_SEPARATOR = " > "
REMEDY_COLUMNS = ("abbrev", "name")
RUBRIC_COLUMNS = ("chapter", "rubric", "remedy", "grade")


class DataFormatError(ValueError):
    """Raised when a dataset file does not match the documented format."""


@dataclass(frozen=True)
class RemedyRow:
    abbrev: str
    name: str


@dataclass
class RubricEntry:
    chapter: str
    path: str
    grades: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Manifest:
    name: str
    is_sample: bool
    remedies: str
    kent_rubrics: str
    materia_medica: str


def _read_csv(text: str, columns: tuple[str, ...], label: str) -> list[tuple[int, dict]]:
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    if tuple(reader.fieldnames or ()) != columns:
        raise DataFormatError(f"{label}: header must be {','.join(columns)}")
    rows = []
    for row in reader:
        values = {k: (row[k] or "").strip() for k in columns}
        if not all(values.values()):
            raise DataFormatError(f"{label} line {reader.line_num}: empty value")
        rows.append((reader.line_num, values))
    return rows


def parse_manifest(text: str) -> Manifest:
    """Parse dataset.json manifest."""
    try:
        data = json.loads(text)
        return Manifest(
            name=str(data["name"]),
            is_sample=bool(data["is_sample"]),
            remedies=str(data["remedies"]),
            kent_rubrics=str(data["kent_rubrics"]),
            materia_medica=str(data["materia_medica"]),
        )
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise DataFormatError(f"manifest: {exc}") from exc


def parse_remedies(text: str) -> list[RemedyRow]:
    """Parse remedies CSV (abbrev,name); abbreviations must be unique."""
    result: list[RemedyRow] = []
    seen: set[str] = set()
    for line, row in _read_csv(text, REMEDY_COLUMNS, "remedies"):
        if row["abbrev"] in seen:
            raise DataFormatError(f"remedies line {line}: duplicate abbrev {row['abbrev']!r}")
        seen.add(row["abbrev"])
        result.append(RemedyRow(row["abbrev"], row["name"]))
    return result


def _parse_grade(raw: str, line: int) -> int:
    if raw not in {"1", "2", "3"}:
        raise DataFormatError(f"kent line {line}: grade must be 1, 2 or 3, got {raw!r}")
    return int(raw)


def parse_rubrics(text: str, known_abbrevs: set[str]) -> list[RubricEntry]:
    """Parse Kent CSV (chapter,rubric,remedy,grade) into rubrics with remedy grades."""
    entries: dict[str, RubricEntry] = {}
    for line, row in _read_csv(text, RUBRIC_COLUMNS, "kent"):
        if row["remedy"] not in known_abbrevs:
            raise DataFormatError(f"kent line {line}: unknown remedy {row['remedy']!r}")
        path = f"{row['chapter']}{PATH_SEPARATOR}{row['rubric']}"
        entry = entries.setdefault(path, RubricEntry(row["chapter"], path))
        if entry.chapter != row["chapter"]:
            raise DataFormatError(f"kent line {line}: rubric chapter mismatch")
        if row["remedy"] in entry.grades:
            raise DataFormatError(f"kent line {line}: duplicate remedy in rubric")
        entry.grades[row["remedy"]] = _parse_grade(row["grade"], line)
    return list(entries.values())


def parse_materia_medica(text: str, known_abbrevs: set[str]) -> dict[str, list[tuple[str, str]]]:
    """Parse materia medica JSON into {abbrev: [(heading, body), ...]}."""
    try:
        data = json.loads(text)
        remedies = data["remedies"]
        result: dict[str, list[tuple[str, str]]] = {}
        for item in remedies:
            abbrev = item["abbrev"]
            if abbrev not in known_abbrevs:
                raise DataFormatError(f"materia medica: unknown remedy {abbrev!r}")
            if abbrev in result:
                raise DataFormatError(f"materia medica: duplicate remedy {abbrev!r}")
            result[abbrev] = [(str(s["heading"]), str(s["body"])) for s in item["sections"]]
        return result
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise DataFormatError(f"materia medica: {exc}") from exc
