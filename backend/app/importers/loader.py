"""Load a validated dataset into the database, replacing existing data atomically."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from app.importers.parsing import (
    parse_manifest,
    parse_materia_medica,
    parse_remedies,
    parse_rubrics,
)
from app.models import DatasetInfo, MateriaMedicaSection, Remedy, Rubric, RubricRemedy

SAMPLE_MANIFEST = Path(__file__).resolve().parents[2] / "data" / "sample" / "dataset.json"


@dataclass(frozen=True)
class LoadSummary:
    name: str
    is_sample: bool
    remedies: int
    rubrics: int
    grades: int
    mm_sections: int


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_dataset(session: Session, manifest_path: Path) -> LoadSummary:
    """Parse every file first, then replace all repertory data in one transaction."""
    base = manifest_path.parent
    manifest = parse_manifest(_read(manifest_path))
    remedies = parse_remedies(_read(base / manifest.remedies))
    abbrevs = {r.abbrev for r in remedies}
    rubrics = parse_rubrics(_read(base / manifest.kent_rubrics), abbrevs)
    materia = parse_materia_medica(_read(base / manifest.materia_medica), abbrevs)

    remedy_ids = {r.abbrev: i for i, r in enumerate(remedies, start=1)}
    remedy_rows = [
        {"id": remedy_ids[r.abbrev], "abbrev": r.abbrev, "name": r.name} for r in remedies
    ]
    rubric_rows = [
        {"id": i, "chapter": e.chapter, "path": e.path, "search_text": e.path.lower()}
        for i, e in enumerate(rubrics, start=1)
    ]
    grade_rows = [
        {"rubric_id": i, "remedy_id": remedy_ids[abbrev], "grade": grade}
        for i, e in enumerate(rubrics, start=1)
        for abbrev, grade in e.grades.items()
    ]
    section_rows = [
        {"remedy_id": remedy_ids[abbrev], "position": pos, "heading": heading, "body": body}
        for abbrev, sections in materia.items()
        for pos, (heading, body) in enumerate(sections)
    ]

    with session.begin():
        for model in (RubricRemedy, MateriaMedicaSection, Rubric, Remedy, DatasetInfo):
            session.execute(delete(model))
        session.execute(insert(Remedy), remedy_rows)
        if rubric_rows:
            session.execute(insert(Rubric), rubric_rows)
        if grade_rows:
            session.execute(insert(RubricRemedy), grade_rows)
        if section_rows:
            session.execute(insert(MateriaMedicaSection), section_rows)
        session.add(
            DatasetInfo(
                name=manifest.name, is_sample=manifest.is_sample, loaded_at=datetime.now(UTC)
            )
        )

    return LoadSummary(
        manifest.name,
        manifest.is_sample,
        len(remedy_rows),
        len(rubric_rows),
        len(grade_rows),
        len(section_rows),
    )
