"""
test_count_handler.py — Tests for the COUNT handler.
All tests verify zero LLM calls and correct Python-only counting logic.
"""
import pytest
from app.agent.count_handler import handle_count, _parse_experience_filter, _parse_skill_filter
from app.agent.ingest_handler import _resume_store, _jd_store
from app.models.resume import Resume
from app.models.jd import JobDescription


def make_resume(id, name, skills, exp_years):
    return Resume(
        id=id,
        candidate_name=name,
        raw_text=f"{name} resume",
        skills=skills,
        experience_years=exp_years,
        education="B.Sc CS",
        projects=[],
    )


@pytest.fixture(autouse=True)
def populate_stores():
    """Populate in-memory stores with test data before each test."""
    _resume_store.clear()
    _jd_store.clear()

    resumes = [
        make_resume("r1", "Alice Chen", ["Python", "FastAPI", "PostgreSQL", "AWS"], 5.0),
        make_resume("r2", "Bob Smith", ["Python", "Django", "MySQL"], 2.5),
        make_resume("r3", "Carol White", ["Java", "Spring Boot", "PostgreSQL"], 4.0),
        make_resume("r4", "David Lee", ["Python", "Flask", "PostgreSQL", "AWS"], 3.5),
        make_resume("r5", "Eve Johnson", ["JavaScript", "Node.js", "MongoDB"], 1.5),
    ]
    for r in resumes:
        _resume_store[r.id] = r

    yield

    _resume_store.clear()
    _jd_store.clear()


class TestTotalCount:
    def test_total_count_no_filter(self):
        result = handle_count("how many applicants do we have?")
        assert result["count"] == 5
        assert "5" in result["response"]
        assert result["used_llm_for_answer"] is False

    def test_total_count_phrasing_variants(self):
        for query in ["how many resumes?", "count of candidates", "number of applicants"]:
            result = handle_count(query)
            assert result["used_llm_for_answer"] is False


class TestExperienceFilter:
    def test_parse_experience_5_plus(self):
        assert _parse_experience_filter("how many have 5+ years?") == 5.0

    def test_parse_experience_more_than(self):
        assert _parse_experience_filter("candidates with more than 3 years experience") == 3.0

    def test_parse_experience_at_least(self):
        assert _parse_experience_filter("at least 4 years experience") == 4.0

    def test_parse_no_filter(self):
        assert _parse_experience_filter("how many applicants?") is None

    def test_count_with_3_plus_years(self):
        result = handle_count("how many have 3+ years of experience?")
        # r1 (5.0), r3 (4.0), r4 (3.5) qualify; r2 (2.5), r5 (1.5) do not
        assert result["count"] == 3
        assert result["used_llm_for_answer"] is False

    def test_count_with_5_plus_years(self):
        result = handle_count("how many candidates have 5+ years experience?")
        # Only r1 (5.0) qualifies
        assert result["count"] == 1
        assert result["used_llm_for_answer"] is False

    def test_count_with_zero_match(self):
        result = handle_count("how many have 10+ years experience?")
        assert result["count"] == 0
        assert result["used_llm_for_answer"] is False


class TestSkillFilter:
    def test_parse_skill_python(self):
        skill = _parse_skill_filter("how many candidates have Python experience?")
        assert skill is not None
        assert skill.lower() == "python"

    def test_count_python_candidates(self):
        result = handle_count("how many candidates have Python skills?")
        # r1, r2, r4 have Python
        assert result["count"] == 3
        assert result["used_llm_for_answer"] is False

    def test_count_aws_candidates(self):
        result = handle_count("how many have AWS experience?")
        # r1, r4 have AWS
        assert result["count"] == 2
        assert result["used_llm_for_answer"] is False


class TestEmptyStore:
    def test_empty_store_returns_zero(self):
        _resume_store.clear()
        result = handle_count("how many applicants?")
        assert result["count"] == 0
        assert result["used_llm_for_answer"] is False
        assert "No resumes" in result["response"] or "0" in result["response"]
