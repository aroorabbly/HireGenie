"""
test_router.py — Tests for IntentRouter.

KEY TEST: Assert COUNT queries NEVER trigger an LLM generation call.
Uses mock/spy on the LLM client to verify this programmatically.
"""
import pytest
from unittest.mock import MagicMock, patch, call
from app.agent.router import IntentRouter, _match_fast_path
from app.services.llm_client import set_llm_client


class MockLLMClient:
    """Mock LLM client that records all calls — used to assert COUNT never calls LLM."""

    def __init__(self):
        self.routing_calls = []
        self.generation_calls = []

    def complete(self, system_prompt, user_prompt, model=None, max_tokens=4096, temperature=0.1):
        self.generation_calls.append({"system": system_prompt, "user": user_prompt})
        return '{"intent": "UNKNOWN", "reasoning": "mock"}'

    def complete_routing(self, system_prompt, user_prompt):
        self.routing_calls.append({"system": system_prompt, "user": user_prompt})
        return '{"intent": "COUNT", "reasoning": "mock routing call"}'

    def complete_generation(self, system_prompt, user_prompt):
        self.generation_calls.append({"system": system_prompt, "user": user_prompt})
        return "Mock generation response"


@pytest.fixture
def router():
    return IntentRouter()


@pytest.fixture
def mock_llm():
    """Inject a mock LLM client and clean up after test."""
    mock = MockLLMClient()
    set_llm_client(mock)
    yield mock
    set_llm_client(None)


# ── COUNT Fast-Path Tests ─────────────────────────────────────────────────────

class TestCountFastPath:
    """Critical: COUNT queries must NEVER trigger LLM calls (not even routing LLM)."""

    COUNT_QUERIES = [
        "how many applicants do we have?",
        "How many resumes have been uploaded?",
        "What is the count of candidates?",
        "how many candidates have Python skills?",
        "number of applicants in the system",
        "total candidates",
        "how many people applied?",
        "how many have 5+ years experience?",
    ]

    @pytest.mark.parametrize("query", COUNT_QUERIES)
    def test_count_intent_matched_via_fast_path(self, router, query):
        """COUNT queries must be classified via fast-path (no LLM call)."""
        decision = router.classify_intent(query)
        assert decision.intent == "COUNT", f"Expected COUNT for '{query}', got {decision.intent}"
        assert decision.matched_fast_path is True, f"Expected fast-path match for '{query}'"

    @pytest.mark.parametrize("query", COUNT_QUERIES)
    def test_count_zero_llm_calls(self, router, mock_llm, query):
        """
        CRITICAL TEST: COUNT via fast-path must make ZERO LLM calls.
        Not even the routing LLM should be called.
        """
        router.classify_intent(query)

        assert len(mock_llm.routing_calls) == 0, (
            f"COUNT query triggered LLM routing call! query='{query}'\n"
            f"Routing calls: {mock_llm.routing_calls}"
        )
        assert len(mock_llm.generation_calls) == 0, (
            f"COUNT query triggered LLM generation call! query='{query}'\n"
            f"Generation calls: {mock_llm.generation_calls}"
        )

    def test_count_fast_path_function_directly(self):
        """Test the _match_fast_path function directly for COUNT patterns."""
        result = _match_fast_path("how many applicants do we have?")
        assert result is not None
        assert result[0] == "COUNT"

        result = _match_fast_path("how many have 3+ years experience?")
        assert result is not None
        assert result[0] == "COUNT"


# ── Other Intent Tests ────────────────────────────────────────────────────────

class TestOtherFastPaths:

    def test_ingest_fast_path(self, router, mock_llm):
        decision = router.classify_intent("here's the job description for the role")
        assert decision.intent == "INGEST"
        assert decision.matched_fast_path is True
        assert len(mock_llm.routing_calls) == 0  # Fast-path — no LLM

    def test_live_lookup_fast_path_salary(self, router, mock_llm):
        decision = router.classify_intent("what's the salary for a Python backend engineer?")
        assert decision.intent == "LIVE_LOOKUP"
        assert decision.matched_fast_path is True
        assert len(mock_llm.routing_calls) == 0

    def test_live_lookup_fast_path_market(self, router, mock_llm):
        decision = router.classify_intent("what is the market rate for this role?")
        assert decision.intent == "LIVE_LOOKUP"
        assert decision.matched_fast_path is True

    def test_generate_fast_path_rewrite(self, router, mock_llm):
        decision = router.classify_intent("rewrite the job description for a startup")
        assert decision.intent == "GENERATE"
        assert decision.matched_fast_path is True

    def test_generate_fast_path_interview(self, router, mock_llm):
        decision = router.classify_intent("generate interview questions for Alice")
        assert decision.intent == "GENERATE"
        assert decision.matched_fast_path is True

    def test_screen_fast_path(self, router, mock_llm):
        decision = router.classify_intent("show me the top candidates for this role")
        assert decision.intent == "SCREEN"
        assert decision.matched_fast_path is True
        assert len(mock_llm.routing_calls) == 0  # Fast-path — no LLM

    def test_screen_shortlist_fast_path(self, router, mock_llm):
        decision = router.classify_intent("give me the shortlist")
        assert decision.intent == "SCREEN"
        assert decision.matched_fast_path is True


class TestLLMFallback:
    """Queries with no fast-path match should fall through to LLM classifier."""

    def test_ambiguous_query_calls_llm(self, router, mock_llm):
        """An ambiguous query with no fast-path match should call the routing LLM."""
        # This query has no obvious fast-path keyword
        query = "tell me about the engineering candidates we received"
        decision = router.classify_intent(query)
        # LLM was called (routing call)
        assert len(mock_llm.routing_calls) == 1, "Expected exactly one routing LLM call for ambiguous query"
        assert decision.matched_fast_path is False

    def test_llm_fallback_returns_valid_intent(self, router):
        """LLM fallback should return a valid RouterDecision with a known intent."""
        mock = MockLLMClient()
        mock.complete_routing = lambda system_prompt, user_prompt: '{"intent": "SCREEN", "reasoning": "LLM classified as screen"}'
        set_llm_client(mock)

        decision = router.classify_intent("please analyze the talent pool")
        assert decision.intent in {"INGEST", "COUNT", "SCREEN", "GENERATE", "LIVE_LOOKUP", "UNKNOWN"}
        set_llm_client(None)


class TestRouterDecisionModel:
    """Test RouterDecision model fields."""

    def test_decision_has_required_fields(self, router, mock_llm):
        decision = router.classify_intent("how many applicants?")
        assert decision.query == "how many applicants?"
        assert decision.intent == "COUNT"
        assert isinstance(decision.matched_fast_path, bool)
        assert isinstance(decision.reasoning, str)
        assert len(decision.reasoning) > 0
