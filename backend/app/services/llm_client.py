"""
llm_client.py — Thin wrapper over LLM providers. Swappable via LLMClient interface.

Supports:
  - Groq (default) — fast Llama 3 inference, free tier, OpenAI-compatible API
  - Anthropic Claude — original spec provider
  - OpenAI — drop-in via same interface

Set LLM_PROVIDER in .env to switch: "groq" | "anthropic" | "openai"
"""
from abc import ABC, abstractmethod
from typing import Optional
from app.config import (
    ANTHROPIC_API_KEY, GROQ_API_KEY, LLM_PROVIDER,
    ROUTING_MODEL, GENERATION_MODEL, LLM_MAX_TOKENS, LLM_TEMPERATURE
)


class LLMClient(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> str:
        """Send a completion request and return the response text."""
        ...

    def complete_routing(self, system_prompt: str, user_prompt: str) -> str:
        """Use the small/cheap routing model."""
        return self.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=ROUTING_MODEL,
            max_tokens=512,
            temperature=0.0,
        )

    def complete_generation(self, system_prompt: str, user_prompt: str) -> str:
        """Use the capable generation model."""
        return self.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=GENERATION_MODEL,
            max_tokens=LLM_MAX_TOKENS,
            temperature=LLM_TEMPERATURE,
        )


# ── Groq Client (default) ─────────────────────────────────────────────────────

class GroqClient(LLMClient):
    """
    Groq LLM client using OpenAI-compatible API.
    Fast Llama 3 inference. Free tier available.
    Models: llama-3.1-8b-instant (routing), llama-3.3-70b-versatile (generation)
    """

    def __init__(self, api_key: Optional[str] = None):
        from groq import Groq
        self._client = Groq(api_key=api_key or GROQ_API_KEY)

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> str:
        model = model or GENERATION_MODEL
        response = self._client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content


# ── Anthropic Client ──────────────────────────────────────────────────────────

class AnthropicClient(LLMClient):
    """Anthropic Claude implementation."""

    def __init__(self, api_key: Optional[str] = None):
        import anthropic
        self._client = anthropic.Anthropic(api_key=api_key or ANTHROPIC_API_KEY)

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> str:
        model = model or GENERATION_MODEL
        message = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return message.content[0].text

    def complete_routing(self, system_prompt: str, user_prompt: str) -> str:
        """Override: use cheap haiku for routing."""
        return self.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=ROUTING_MODEL,
            max_tokens=512,
            temperature=0.0,
        )


# ── Gemini Client ─────────────────────────────────────────────────────────────

class GeminiClient(LLMClient):
    """
    Google Gemini implementation using google-genai SDK.
    Models: gemini-2.0-flash-lite (routing), gemini-2.0-flash (generation)
    """

    def __init__(self, api_key: Optional[str] = None):
        from google import genai
        from app.config import GEMINI_API_KEY
        self._client = genai.Client(api_key=api_key or GEMINI_API_KEY)

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> str:
        from google.genai import types
        model = model or GENERATION_MODEL
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
            temperature=temperature,
        )
        response = self._client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=config,
        )
        return response.text


# ── OpenAI Client ─────────────────────────────────────────────────────────────

class OpenAIClient(LLMClient):
    """OpenAI GPT implementation — drop-in alternative."""

    def __init__(self, api_key: Optional[str] = None):
        import openai
        self._client = openai.OpenAI(api_key=api_key or "")

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> str:
        model = model or "gpt-4o-mini"
        response = self._client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content


# ── Mock Client (Offline/Fallback) ────────────────────────────────────────────

class MockClient(LLMClient):
    """
    Mock LLM client for offline execution.
    Generates realistic looking mock responses based on heuristics.
    """

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> str:
        import json
        p_lower = user_prompt.lower()
        sys_lower = system_prompt.lower()

        # 1. Screening justification mock (precedence over JD text parsing)
        if "justification" in sys_lower or "justification" in p_lower or "assessment" in p_lower:
            name = "The candidate"
            import re
            name_match = re.search(r'CANDIDATE:\s*([^\n]+)', user_prompt)
            if name_match:
                name = name_match.group(1).strip()
            score_match = re.search(r'MATCH SCORE:\s*([^\n]+)', user_prompt)
            score = score_match.group(1).strip() if score_match else "80.0/100"
            return f"{name} shows a strong match score of {score}. They have good experience and possess the core required skills for the position."

        # 2. Job Description structured extraction mock
        if "job description" in sys_lower or "jd" in p_lower:
            return json.dumps({
                "id": "jd-backend-engineer",
                "role_title": "Senior Backend Engineer",
                "required_skills": ["Python", "FastAPI", "PostgreSQL", "AWS"],
                "nice_to_have_skills": ["Docker", "Kubernetes", "Redis"],
                "min_experience_years": 3.0,
                "max_experience_years": 6.0,
                "responsibilities": ["Build scalable APIs", "Optimize SQL queries", "Manage AWS infrastructure"],
                "location": "Remote",
                "raw_text": user_prompt
            })

        # 3. Resume structured extraction mock
        if "resume" in sys_lower:
            # Try to guess candidate name from the resume text (ignoring prompt wrappers)
            name = "John Doe"
            lines = [l.strip() for l in user_prompt.split("\n") if l.strip()]
            for line in lines:
                # Skip any lines that look like prompt headers
                if "extract" in line.lower() or "resume" in line.lower() or "system:" in line.lower() or "user:" in line.lower():
                    continue
                if len(line) > 3 and "@" not in line and "|" not in line:
                    name = line
                    break
            
            # Simple heuristic skill extraction
            found_skills = []
            for skill in ["Python", "FastAPI", "PostgreSQL", "AWS", "Docker", "React", "Node.js", "Java", "Ruby", "Django"]:
                if skill.lower() in p_lower:
                    found_skills.append(skill)
            if not found_skills:
                found_skills = ["Python", "PostgreSQL"]

            # Guess experience
            exp = 3.0
            import re
            exp_match = re.search(r'(\d+)\+?\s*years?', p_lower)
            if exp_match:
                exp = float(exp_match.group(1))

            return json.dumps({
                "id": f"resume-{name.lower().replace(' ', '-')}",
                "candidate_name": name,
                "skills": found_skills,
                "experience_years": exp,
                "education": "B.Sc. Computer Science" if "computer science" in p_lower or "b.sc" in p_lower else "Software Engineering Degree",
                "projects": ["Collaborated on backend API design", "Integrated third-party services"],
                "raw_text": user_prompt
            })

        # 4. Intent Router Mock (if complete_routing is bypassed)
        if "routing" in sys_lower:
            return json.dumps({
                "intent": "SCREEN",
                "reasoning": "Mock routed to SCREEN"
            })

        # 5. Generic response
        return "Offline mock agent response. The system is currently running in offline mock mode. Set up active API keys to enable live model calls."


# ── Factory ───────────────────────────────────────────────────────────────────

def create_llm_client(provider: Optional[str] = None) -> LLMClient:
    """Create the appropriate LLM client based on LLM_PROVIDER env var."""
    p = (provider or LLM_PROVIDER).lower()
    if p == "mock":
        print("[LLM] Using Mock provider (Offline Mode)")
        return MockClient()
    elif p == "groq":
        print(f"[LLM] Using Groq provider (routing={ROUTING_MODEL}, generation={GENERATION_MODEL})")
        return GroqClient()
    elif p == "gemini":
        print(f"[LLM] Using Google Gemini provider (routing={ROUTING_MODEL}, generation={GENERATION_MODEL})")
        return GeminiClient()
    elif p == "anthropic":
        print(f"[LLM] Using Anthropic provider (routing={ROUTING_MODEL}, generation={GENERATION_MODEL})")
        return AnthropicClient()
    elif p == "openai":
        print(f"[LLM] Using OpenAI provider")
        return OpenAIClient()
    else:
        # Fallback to mock if not recognized
        print(f"[LLM] Unknown provider '{p}'. Falling back to Mock client.")
        return MockClient()


# ── Module-level singleton ────────────────────────────────────────────────────

_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = create_llm_client()
    return _llm_client


def set_llm_client(client: Optional[LLMClient]) -> None:
    """Allow injection of a mock/test client. Pass None to reset."""
    global _llm_client
    _llm_client = client
