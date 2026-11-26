"""Fetch grades from the DB and run the pure scoring engine."""

from collections import defaultdict
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Remedy, Rubric, RubricRemedy
from app.scoring.engine import RemedyResult, SelectedRubric, repertorize


class UnknownRubricError(LookupError):
    """Raised when a selected rubric id does not exist."""

    def __init__(self, missing: set[int]) -> None:
        super().__init__(f"unknown rubric ids: {sorted(missing)}")
        self.missing = missing


def load_grades(db: Session, rubric_ids: set[int]) -> dict[int, dict[int, int]]:
    """Return {rubric_id: {remedy_id: grade}} for the given rubrics."""
    table: dict[int, dict[int, int]] = defaultdict(dict)
    rows = db.execute(
        select(RubricRemedy.rubric_id, RubricRemedy.remedy_id, RubricRemedy.grade).where(
            RubricRemedy.rubric_id.in_(rubric_ids)
        )
    )
    for rubric_id, remedy_id, grade in rows:
        table[rubric_id][remedy_id] = grade
    return table


def run_repertorization(
    db: Session, selected: Sequence[SelectedRubric], thresholds: Sequence[float], top_n: int
) -> list[RemedyResult]:
    """Validate rubric ids exist, then score with the pure engine."""
    ids = {s.rubric_id for s in selected}
    existing = set(db.scalars(select(Rubric.id).where(Rubric.id.in_(ids))))
    if missing := ids - existing:
        raise UnknownRubricError(missing)
    grades = load_grades(db, ids)
    remedy_ids = {rid for per_rubric in grades.values() for rid in per_rubric}
    names = dict(db.execute(select(Remedy.id, Remedy.name).where(Remedy.id.in_(remedy_ids))).all())
    return repertorize(selected, grades, names, thresholds, top_n)
