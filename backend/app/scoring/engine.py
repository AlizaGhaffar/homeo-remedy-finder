"""Kent repertorization scoring rules (source of truth: CLAUDE.md).

remedy_score  = sum(grade * weight) over selected rubrics where the remedy appears
max_possible  = sum(3 * weight) over ALL selected rubrics
match_percent = remedy_score / max_possible * 100
coverage      = rubrics covered / rubrics selected
Sort: score desc, coverage desc, remedy name asc. Return top N.

Everything here is a pure function over plain data.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

MIN_GRADE, MAX_GRADE = 1, 3
MIN_WEIGHT, MAX_WEIGHT = 1, 3
MIN_STARS, MAX_STARS = 1, 5

# rubric_id -> {remedy_id -> grade}
GradeTable = Mapping[int, Mapping[int, int]]


@dataclass(frozen=True)
class SelectedRubric:
    """A rubric chosen by the doctor with its importance weight (1-3)."""

    rubric_id: int
    weight: int = 1


@dataclass(frozen=True)
class RemedyResult:
    """Scoring outcome for one remedy."""

    remedy_id: int
    name: str
    score: int
    max_possible: int
    match_percent: float
    covered: int
    selected: int
    coverage: float
    stars: int


def validate_weight(weight: int) -> None:
    """Raise ValueError if weight is outside 1-3."""
    if not MIN_WEIGHT <= weight <= MAX_WEIGHT:
        raise ValueError(f"weight must be {MIN_WEIGHT}-{MAX_WEIGHT}, got {weight}")


def validate_grade(grade: int) -> None:
    """Raise ValueError if grade is outside 1-3."""
    if not MIN_GRADE <= grade <= MAX_GRADE:
        raise ValueError(f"grade must be {MIN_GRADE}-{MAX_GRADE}, got {grade}")


def validate_selection(selected: Sequence[SelectedRubric]) -> None:
    """Check weights are valid and no rubric is selected twice."""
    seen: set[int] = set()
    for item in selected:
        validate_weight(item.weight)
        if item.rubric_id in seen:
            raise ValueError(f"rubric {item.rubric_id} selected more than once")
        seen.add(item.rubric_id)


def max_possible(selected: Sequence[SelectedRubric]) -> int:
    """Sum of 3 * weight over all selected rubrics."""
    return sum(MAX_GRADE * item.weight for item in selected)


def raw_scores(
    selected: Sequence[SelectedRubric], grades: GradeTable
) -> dict[int, tuple[int, int]]:
    """Return {remedy_id: (score, covered_count)} for remedies in any selected rubric."""
    totals: dict[int, tuple[int, int]] = {}
    for item in selected:
        for remedy_id, grade in grades.get(item.rubric_id, {}).items():
            validate_grade(grade)
            score, covered = totals.get(remedy_id, (0, 0))
            totals[remedy_id] = (score + grade * item.weight, covered + 1)
    return totals


def stars_for(match_percent: float, thresholds: Sequence[float]) -> int:
    """Map a match % to 1-5 stars: 1 + number of thresholds reached (inclusive)."""
    reached = sum(1 for t in thresholds if match_percent >= t)
    return max(MIN_STARS, min(MAX_STARS, MIN_STARS + reached))


def repertorize(
    selected: Sequence[SelectedRubric],
    grades: GradeTable,
    remedy_names: Mapping[int, str],
    thresholds: Sequence[float],
    top_n: int = 8,
) -> list[RemedyResult]:
    """Score, rank and return the top_n remedies for the selected rubrics."""
    validate_selection(selected)
    if not selected:
        return []
    maximum = max_possible(selected)
    count = len(selected)
    results = [
        RemedyResult(
            remedy_id=remedy_id,
            name=remedy_names[remedy_id],
            score=score,
            max_possible=maximum,
            match_percent=round(score / maximum * 100, 1),
            covered=covered,
            selected=count,
            coverage=covered / count,
            stars=stars_for(score / maximum * 100, thresholds),
        )
        for remedy_id, (score, covered) in raw_scores(selected, grades).items()
    ]
    results.sort(key=lambda r: (-r.score, -r.coverage, r.name.casefold()))
    return results[:top_n]
