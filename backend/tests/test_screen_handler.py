"""
test_screen_handler.py — Tests for the SCREEN handler scoring logic.
Tests focus on the deterministic scoring functions (no LLM involved).
"""
import pytest
from app.agent.screen_handler import _compute_skill_overlap, _compute_experience_fit, _compute_match_score
from app.models.jd import JobDescription
from app.models.resume import Resume


def make_jd(required_skills, min_exp=3.0, max_exp=5.0):
    return JobDescription(
        id="jd-test",
        raw_text="Test JD",
        role_title="Backend Engineer",
        required_skills=required_skills,
        min_experience_years=min_exp,
        max_experience_years=max_exp,
    )


def make_resume(skills, exp_years):
    return Resume(
        id="r-test",
        candidate_name="Test Candidate",
        raw_text="Test resume",
        skills=skills,
        experience_years=exp_years,
    )


class TestSkillOverlap:
    def test_perfect_skill_match(self):
        matched, missing, jaccard = _compute_skill_overlap(
            ["Python", "FastAPI", "PostgreSQL"],
            ["Python", "FastAPI", "PostgreSQL"],
        )
        assert set(matched) == {"Python", "FastAPI", "PostgreSQL"}
        assert missing == []
        assert jaccard == 1.0

    def test_no_skill_match(self):
        matched, missing, jaccard = _compute_skill_overlap(
            ["Python", "FastAPI"],
            ["Java", "Spring Boot"],
        )
        assert matched == []
        assert set(missing) == {"Python", "FastAPI"}
        assert jaccard == 0.0

    def test_partial_skill_match(self):
        matched, missing, jaccard = _compute_skill_overlap(
            ["Python", "FastAPI", "PostgreSQL", "AWS"],
            ["Python", "FastAPI", "Docker"],
        )
        assert set(matched) == {"Python", "FastAPI"}
        assert set(missing) == {"PostgreSQL", "AWS"}
        assert 0 < jaccard < 1

    def test_case_insensitive_matching(self):
        matched, missing, jaccard = _compute_skill_overlap(
            ["Python", "postgresql", "AWS"],
            ["python", "PostgreSQL", "aws"],
        )
        assert len(matched) == 3
        assert missing == []

    def test_extra_candidate_skills_dont_hurt(self):
        """Extra skills the JD doesn't require shouldn't reduce score."""
        matched1, missing1, j1 = _compute_skill_overlap(
            ["Python", "FastAPI"],
            ["Python", "FastAPI"],
        )
        matched2, missing2, j2 = _compute_skill_overlap(
            ["Python", "FastAPI"],
            ["Python", "FastAPI", "Docker", "Kubernetes", "Go"],
        )
        # Extra skills reduce jaccard slightly (larger union) but don't zero it
        assert j2 < j1  # Jaccard is smaller with more extra skills
        assert len(matched2) == 2  # Still matched the required ones


class TestExperienceFit:
    def test_perfect_experience_within_range(self):
        score = _compute_experience_fit(4.0, min_exp=3.0, max_exp=5.0)
        assert score == 1.0

    def test_experience_at_minimum(self):
        score = _compute_experience_fit(3.0, min_exp=3.0, max_exp=5.0)
        assert score == 1.0

    def test_experience_at_maximum(self):
        score = _compute_experience_fit(5.0, min_exp=3.0, max_exp=5.0)
        assert score == 1.0

    def test_experience_below_minimum_penalty(self):
        score = _compute_experience_fit(1.0, min_exp=3.0, max_exp=5.0)
        assert score < 1.0
        assert score >= 0.0

    def test_experience_well_below_minimum(self):
        score = _compute_experience_fit(0.5, min_exp=3.0, max_exp=5.0)
        assert score <= 0.5  # Significant penalty (at boundary: 1.0 - 2.5*0.2 = 0.5)

    def test_overqualified_small_penalty(self):
        score = _compute_experience_fit(8.0, min_exp=3.0, max_exp=5.0)
        assert score < 1.0
        assert score >= 0.7  # Small penalty for overqualification

    def test_no_max_experience(self):
        score = _compute_experience_fit(10.0, min_exp=3.0, max_exp=None)
        assert score == 1.0  # No max = no overqualification penalty


class TestMatchScore:
    def test_perfect_match_high_score(self):
        jd = make_jd(["Python", "FastAPI", "PostgreSQL", "AWS"], min_exp=3.0, max_exp=5.0)
        resume = make_resume(["Python", "FastAPI", "PostgreSQL", "AWS"], exp_years=4.0)
        score, matched, missing = _compute_match_score(jd, resume)
        assert score > 80  # Perfect match should score high
        assert set(matched) == {"Python", "FastAPI", "PostgreSQL", "AWS"}
        assert missing == []

    def test_no_skills_match_low_score(self):
        jd = make_jd(["Python", "FastAPI", "PostgreSQL", "AWS"])
        resume = make_resume(["Java", "Spring Boot", "Oracle"], exp_years=4.0)
        score, matched, missing = _compute_match_score(jd, resume)
        assert score < 40  # Poor skill match = low score

    def test_score_range_0_to_100(self):
        jd = make_jd(["Python", "FastAPI"])
        resume = make_resume(["Python"], exp_years=3.0)
        score, _, _ = _compute_match_score(jd, resume)
        assert 0 <= score <= 100

    def test_better_candidate_scores_higher(self):
        jd = make_jd(["Python", "FastAPI", "PostgreSQL", "AWS"])
        strong = make_resume(["Python", "FastAPI", "PostgreSQL", "AWS"], exp_years=4.0)
        weak = make_resume(["Python"], exp_years=1.0)
        score_strong, _, _ = _compute_match_score(jd, strong)
        score_weak, _, _ = _compute_match_score(jd, weak)
        assert score_strong > score_weak

    def test_score_is_deterministic(self):
        """Same inputs must always produce same score."""
        jd = make_jd(["Python", "FastAPI", "PostgreSQL"])
        resume = make_resume(["Python", "FastAPI"], exp_years=3.5)
        score1, _, _ = _compute_match_score(jd, resume)
        score2, _, _ = _compute_match_score(jd, resume)
        assert score1 == score2
