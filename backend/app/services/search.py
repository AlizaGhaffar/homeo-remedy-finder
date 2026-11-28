"""Text search for rubrics (by symptom sentence) and remedies (every typed word must appear)."""

from dataclasses import dataclass

from sqlalchemy import ColumnElement, case, exists, func, literal, or_, select
from sqlalchemy.orm import Session

from app.models import Remedy, Rubric, RubricRemedy
from app.services.phrases import Vocabulary, split_parts, translate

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


def _contains(word: str) -> ColumnElement[bool]:
    return Rubric.search_text.like(f"%{_escape_like(word)}%", escape=LIKE_ESCAPE)


def unknown_words(db: Session, words: list[str]) -> list[str]:
    """Words that appear in no rubric at all (typos or words the repertory never uses)."""
    return [w for w in words if not db.scalar(select(exists().where(_contains(w))))]


def search_rubrics(db: Session, words: list[str], limit: int) -> tuple[list[RubricHit], bool]:
    """Rubrics containing the most of words, shortest (most general) first.

    Returns the hits and whether they contain every word. If some rubric has every
    word, only such rubrics are returned; otherwise the closest ones are.
    """
    if not words:
        return [], False
    remedy_count = (
        select(func.count())
        .where(RubricRemedy.rubric_id == Rubric.id)
        .correlate(Rubric)
        .scalar_subquery()
    )
    hits = sum((case((_contains(w), 1), else_=0) for w in words), start=literal(0))
    stmt = (
        select(Rubric.id, Rubric.chapter, Rubric.path, remedy_count, hits)
        .where(hits > 0)
        .order_by(hits.desc(), func.length(Rubric.path), Rubric.path)
        .limit(limit)
    )
    rows = db.execute(stmt).all()
    all_matched = bool(rows) and rows[0][4] == len(words)
    return [RubricHit(*r[:4]) for r in rows if not all_matched or r[4] == len(words)], all_matched


@dataclass(frozen=True)
class SymptomPart:
    text: str
    words: list[str]
    unknown_words: list[str]
    all_words_matched: bool
    rubrics: list[RubricHit]


def search_sentence(
    db: Session, sentence: str, vocabulary: Vocabulary, limit: int, max_parts: int
) -> list[SymptomPart]:
    """Split a sentence into symptoms, translate each with the word list, find rubrics."""
    parts: list[SymptomPart] = []
    for text in split_parts(sentence)[:max_parts]:
        words = translate(text, vocabulary)
        unknown = unknown_words(db, words)
        rubrics, all_matched = search_rubrics(db, [w for w in words if w not in unknown], limit)
        parts.append(SymptomPart(text, words, unknown, all_matched, rubrics))
    return parts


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
