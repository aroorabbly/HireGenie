"""
test_ingest_handler.py — Tests for ingest handler logic.
Uses mock LLM client to test parsing without real API calls.
"""
import pytest
import json
from app.agent.ingest_handler import parse_jd, parse_resume, _clean_llm_json, _resume_store, _jd_store
from app.services.llm_client import set_llm_client


class MockLLMForIngest:
    """Returns valid JSON matching the expected schema."""

    JD_RESPONSE = json.dumps({
        "id": "jd-backend-engineer",
        "raw_text": "placeholder",
        "role_title": "Backend Engineer",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "AWS"],
        "nice_to_have_skills": ["Docker"],
        "min_experience_years": 3.0,
        "max_experience_years": 5.0,
        "responsibilities": ["Build REST APIs", "Manage AWS infrastructure"],
        "location": "Remote",
    })

    RESUME_RESPONSE = json.dumps({
        "id": "resume-alice-chen",
        "raw_text": "placeholder",
        "candidate_name": "Alice Chen",
        "skills": ["Python", "FastAPI", "PostgreSQL", "AWS"],
        "experience_years": 5.0,
        "education": "B.Sc. Computer Science",
        "projects": ["Built microservices platform"],
    })

    def complete(self, system_prompt, user_prompt, **kwargs):
        if "job description" in system_prompt.lower() or "jd" in user_prompt.lower():
            return self.JD_RESPONSE
        return self.RESUME_RESPONSE

    def complete_routing(self, system_prompt, user_prompt):
        return '{"intent": "INGEST", "reasoning": "mock"}'

    def complete_generation(self, system_prompt, user_prompt):
        if "job description" in system_prompt.lower():
            return self.JD_RESPONSE
        return self.RESUME_RESPONSE


@pytest.fixture(autouse=True)
def inject_mock_llm():
    mock = MockLLMForIngest()
    set_llm_client(mock)
    _resume_store.clear()
    _jd_store.clear()
    yield
    set_llm_client(None)
    _resume_store.clear()
    _jd_store.clear()


class TestCleanLLMJson:
    def test_strips_markdown_fences(self):
        raw = "```json\n{\"key\": \"value\"}\n```"
        cleaned = _clean_llm_json(raw)
        assert cleaned == '{"key": "value"}'

    def test_strips_plain_fences(self):
        raw = "```\n{\"key\": \"value\"}\n```"
        cleaned = _clean_llm_json(raw)
        assert cleaned == '{"key": "value"}'

    def test_clean_json_unchanged(self):
        raw = '{"key": "value"}'
        assert _clean_llm_json(raw) == raw

    def test_strips_whitespace(self):
        raw = "   {\"key\": \"value\"}   "
        assert _clean_llm_json(raw) == '{"key": "value"}'


class TestParseJD:
    def test_parse_jd_returns_job_description(self):
        from app.models.jd import JobDescription
        jd = parse_jd("Backend Engineer role requiring Python and FastAPI")
        assert isinstance(jd, JobDescription)
        assert jd.role_title == "Backend Engineer"
        assert "Python" in jd.required_skills

    def test_parse_jd_preserves_raw_text(self):
        raw = "Backend Engineer role requiring Python and FastAPI"
        jd = parse_jd(raw)
        assert jd.raw_text == raw

    def test_parse_jd_has_valid_experience(self):
        jd = parse_jd("Backend Engineer 3-5 years Python")
        assert jd.min_experience_years >= 0
        assert isinstance(jd.min_experience_years, float)

    def test_parse_jd_has_id(self):
        jd = parse_jd("Backend Engineer")
        assert jd.id is not None
        assert len(jd.id) > 0


class TestParseResume:
    def test_parse_resume_returns_resume(self):
        from app.models.resume import Resume
        resume = parse_resume("Alice Chen - 5 years Python engineer")
        assert isinstance(resume, Resume)
        assert resume.candidate_name == "Alice Chen"

    def test_parse_resume_preserves_raw_text(self):
        raw = "Alice Chen - Python developer with 5 years experience"
        resume = parse_resume(raw)
        assert resume.raw_text == raw

    def test_parse_resume_has_skills(self):
        resume = parse_resume("Alice Chen Python FastAPI engineer")
        assert len(resume.skills) > 0

    def test_parse_resume_experience_is_non_negative(self):
        resume = parse_resume("Alice Chen 5 years experience")
        assert resume.experience_years >= 0
