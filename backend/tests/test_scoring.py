"""Tests for the pure scoring engine (rules from CLAUDE.md)."""

import pytest

from app.scoring.engine import (
    SelectedRubric,
    max_possible,
    raw_scores,
    repertorize,
    stars_for,
    validate_grade,
    validate_weight,
)

THRESHOLDS = [20.0, 40.0, 60.0, 80.0]
NAMES = {1: "Alpha", 2: "Beta", 3: "Gamma", 4: "Delta"}


def run(selected, grades, names=NAMES, top_n=8):
    return repertorize(selected, grades, names, THRESHOLDS, top_n)


class TestValidation:
    @pytest.mark.parametrize("w", [1, 2, 3])
    def test_valid_weights(self, w):
        validate_weight(w)

    @pytest.mark.parametrize("w", [0, 4, -1])
    def test_invalid_weights(self, w):
        with pytest.raises(ValueError):
            validate_weight(w)

    @pytest.mark.parametrize("g", [0, 4])
    def test_invalid_grades(self, g):
        with pytest.raises(ValueError):
            validate_grade(g)

    def test_invalid_grade_in_table_rejected(self):
        with pytest.raises(ValueError):
            run([SelectedRubric(10)], {10: {1: 5}})

    def test_duplicate_rubric_rejected(self):
        with pytest.raises(ValueError):
            run([SelectedRubric(10), SelectedRubric(10, 2)], {10: {1: 1}})


class TestFormulas:
    def test_max_possible_uses_all_selected_rubrics(self):
        assert max_possible([SelectedRubric(1, 1), SelectedRubric(2, 3)]) == 3 * 1 + 3 * 3

    def test_raw_scores_weighted_sum_and_coverage(self):
        grades = {10: {1: 3, 2: 1}, 20: {1: 2}}
        selected = [SelectedRubric(10, 2), SelectedRubric(20, 1)]
        assert raw_scores(selected, grades) == {1: (3 * 2 + 2 * 1, 2), 2: (1 * 2, 1)}

    def test_worked_example(self):
        # Rubric 10 (w=2): Alpha 3, Beta 1. Rubric 20 (w=1): Alpha 2, Gamma 3.
        grades = {10: {1: 3, 2: 1}, 20: {1: 2, 3: 3}}
        res = run([SelectedRubric(10, 2), SelectedRubric(20, 1)], grades)
        alpha = res[0]
        assert alpha.name == "Alpha"
        assert alpha.score == 8  # 3*2 + 2*1
        assert alpha.max_possible == 9  # 3*2 + 3*1
        assert alpha.match_percent == pytest.approx(88.9)
        assert alpha.covered == 2 and alpha.selected == 2
        assert alpha.coverage == 1.0
        assert alpha.stars == 5
        assert [r.name for r in res] == ["Alpha", "Gamma", "Beta"]  # 8, 3, 2

    def test_rubric_with_no_remedies_still_counts_in_max(self):
        res = run([SelectedRubric(10), SelectedRubric(99)], {10: {1: 3}})
        assert res[0].max_possible == 6
        assert res[0].match_percent == 50.0
        assert res[0].coverage == 0.5

    def test_empty_selection_returns_empty(self):
        assert run([], {10: {1: 3}}) == []


class TestSorting:
    def test_score_descending(self):
        res = run([SelectedRubric(10)], {10: {1: 1, 2: 3, 3: 2}})
        assert [r.name for r in res] == ["Beta", "Gamma", "Alpha"]

    def test_tie_on_score_broken_by_coverage(self):
        # Alpha: 3 from one rubric (cov 1/2). Beta: 2+1 = 3 from two rubrics (cov 2/2).
        grades = {10: {1: 3, 2: 2}, 20: {2: 1}}
        res = run([SelectedRubric(10), SelectedRubric(20)], grades)
        assert res[0].score == res[1].score == 3
        assert [r.name for r in res] == ["Beta", "Alpha"]

    def test_tie_on_score_and_coverage_broken_by_name(self):
        res = run([SelectedRubric(10)], {10: {4: 2, 3: 2, 2: 2, 1: 2}})
        assert [r.name for r in res] == ["Alpha", "Beta", "Delta", "Gamma"]

    def test_name_tiebreak_is_case_insensitive(self):
        names = {1: "beta", 2: "Alpha"}
        res = run([SelectedRubric(10)], {10: {1: 1, 2: 1}}, names=names)
        assert [r.name for r in res] == ["Alpha", "beta"]


class TestTopN:
    def test_returns_only_top_8(self):
        names = {i: f"R{i:02d}" for i in range(1, 13)}
        grades = {10: {i: 1 + (i % 3) for i in names}}
        res = run([SelectedRubric(10)], grades, names=names)
        assert len(res) == 8
        assert all(r.score >= 2 for r in res)


class TestStars:
    @pytest.mark.parametrize(
        ("pct", "stars"),
        [
            (0, 1),
            (19.9, 1),
            (20, 2),
            (39.9, 2),
            (40, 3),
            (60, 4),
            (79.9, 4),
            (80, 5),
            (100, 5),
        ],
    )
    def test_threshold_boundaries(self, pct, stars):
        assert stars_for(pct, THRESHOLDS) == stars

    def test_thresholds_are_configurable(self):
        assert stars_for(50, [10, 20, 30, 40]) == 5
        assert stars_for(50, [60, 70, 80, 90]) == 1

    def test_stars_use_unrounded_percent(self):
        # 59.96% rounds to 60.0 for display but must not reach the 60 threshold.
        assert stars_for(59.96, THRESHOLDS) == 3
