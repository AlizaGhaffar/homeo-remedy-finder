"""Text search for rubrics and remedies: every typed word must appear."""

from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Remedy, Rubric, RubricRemedy

LIKE_ESCAPE = "\\"


@dataclass(frozen=True)
class RubricHit:
    id: int
    chapter: str
    path: str
    remedy_count: int


@dataclass(frozen=True)
class RemedyHit:
    id: int
    abbrev: str
    name: str


def search_terms(query: str) -> list[str]:
    """Split a query into lowercase words, dropping punctuation-only tokens like '>'."""
    return [w for w in query.lower().replace(",", " ").split() if any(c.isalnum() for c in w)]


def _escape_like(term: str) -> str:
    for ch in (LIKE_ESCAPE, "%", "_"):
        term = term.replace(ch, LIKE_ESCAPE + ch)
    return term


def search_rubrics(db: Session, query: str, limit: int) -> list[RubricHit]:
    """Return up to limit rubrics matching all words, shortest (most general) first."""
    terms = search_terms(query)
    if not terms:
        return []
    remedy_count = (
        select(func.count())
        .where(RubricRemedy.rubric_id == Rubric.id)
        .correlate(Rubric)
        .scalar_subquery()
    )
    stmt = select(Rubric.id, Rubric.chapter, Rubric.path, remedy_count)
    for term in terms:
        stmt = stmt.where(Rubric.search_text.like(f"%{_escape_like(term)}%", escape=LIKE_ESCAPE))
    stmt = stmt.order_by(func.length(Rubric.path), Rubric.path).limit(limit)
    return [RubricHit(*row) for row in db.execute(stmt)]


def search_remedies(db: Session, query: str, limit: int) -> list[RemedyHit]:
    """Return up to limit remedies whose name or abbreviation contains every word, A to Z."""
    terms = search_terms(query)
    if not terms:
        return []
    stmt = select(Remedy.id, Remedy.abbrev, Remedy.name)
    for term in terms:
        pattern = f"%{_escape_like(term)}%"
        stmt = stmt.where(
            or_(
                func.lower(Remedy.name).like(pattern, escape=LIKE_ESCAPE),
                func.lower(Remedy.abbrev).like(pattern, escape=LIKE_ESCAPE),
            )
        )
    stmt = stmt.order_by(func.lower(Remedy.name), Remedy.id).limit(limit)
    return [RemedyHit(*row) for row in db.execute(stmt)]
