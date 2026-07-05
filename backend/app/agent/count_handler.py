"""
count_handler.py — Pure Python counting. ZERO LLM calls. Ever.

This handler is intentionally LLM-free. Any query routed here must be answerable
purely from the structured Resume data in memory. No embeddings, no generation.
"""
import re
from typing import Optional
from app.agent.ingest_handler import get_resume_store, get_jd_store


def _parse_experience_filter(query: str) -> Optional[float]:
    """Extract a minimum experience threshold from a query like 'more than 5 years'."""
    q = query.lower()
    # Patterns like "5+ years", "more than 5 years", "at least 5 years", "over 5 years"
    patterns = [
        r"(\d+(?:\.\d+)?)\+\s*years?",
        r"more than (\d+(?:\.\d+)?)\s*years?",
        r"at least (\d+(?:\.\d+)?)\s*years?",
        r"over (\d+(?:\.\d+)?)\s*years?",
        r"minimum (\d+(?:\.\d+)?)\s*years?",
        r"(\d+(?:\.\d+)?)\s*or more years?",
    ]
    for pattern in patterns:
        match = re.search(pattern, q)
        if match:
            return float(match.group(1))
    return None


def _parse_skill_filter(query: str) -> Optional[str]:
    """Extract a skill keyword from queries like 'how many have Python experience'."""
    q = query.lower()
    # Look for skill mentions after keywords
    patterns = [
        r"(?:with|have|know|using|skilled in|experienced in|proficient in)\s+([a-zA-Z0-9#+.]+(?:\s+[a-zA-Z0-9#+.]+)?)\s+(?:experience|skills?|knowledge)?",
        r"(?:who know|who have)\s+([a-zA-Z0-9#+.]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, q)
        if match:
            skill = match.group(1).strip()
            # Filter out generic words
            stopwords = {"more", "than", "years", "experience", "the", "a", "an"}
            if skill.lower() not in stopwords and len(skill) > 1:
                return skill
    return None


def handle_count(query: str) -> dict:
    """
    Handle COUNT intent. Returns structured response with zero LLM calls.

    Returns dict with:
      - count: int
      - response: str (formatted answer)
      - filter_applied: str (description of any filter used)
      - used_llm_for_answer: bool (always False)
    """
    resume_store = get_resume_store()
    resumes = list(resume_store.values())
    total = len(resumes)

    query_lower = query.lower()

    # ── Check if JD count was asked ───────────────────────────────────────────
    if any(kw in query_lower for kw in ["jd", "job description", "position", "role", "opening"]):
        jd_store = get_jd_store()
        jd_count = len(jd_store)
        return {
            "count": jd_count,
            "response": f"There {'is' if jd_count == 1 else 'are'} {jd_count} job description{'s' if jd_count != 1 else ''} loaded.",
            "filter_applied": "JD count",
            "used_llm_for_answer": False,
        }

    # ── Check for experience filter ───────────────────────────────────────────
    min_exp = _parse_experience_filter(query)
    if min_exp is not None:
        filtered = [r for r in resumes if r.experience_years >= min_exp]
        count = len(filtered)
        names = [r.candidate_name for r in filtered[:5]]
        name_str = ", ".join(names)
        if len(filtered) > 5:
            name_str += f", and {len(filtered) - 5} more"
        return {
            "count": count,
            "response": (
                f"There {'is' if count == 1 else 'are'} {count} candidate{'s' if count != 1 else ''} "
                f"with {min_exp}+ years of experience."
                + (f" ({name_str})" if names else "")
            ),
            "filter_applied": f"experience_years >= {min_exp}",
            "used_llm_for_answer": False,
        }

    # ── Check for skill filter ────────────────────────────────────────────────
    skill_filter = _parse_skill_filter(query)
    if skill_filter:
        skill_lower = skill_filter.lower()
        filtered = [
            r for r in resumes
            if any(skill_lower in s.lower() for s in r.skills)
        ]
        count = len(filtered)
        return {
            "count": count,
            "response": (
                f"There {'is' if count == 1 else 'are'} {count} candidate{'s' if count != 1 else ''} "
                f"with '{skill_filter}' skills."
            ),
            "filter_applied": f"skill contains '{skill_filter}'",
            "used_llm_for_answer": False,
        }

    # ── Default: total applicant count ────────────────────────────────────────
    return {
        "count": total,
        "response": (
            f"There {'is' if total == 1 else 'are'} {total} applicant{'s' if total != 1 else ''} "
            f"in the system."
            + (" No resumes have been loaded yet." if total == 0 else "")
        ),
        "filter_applied": "none",
        "used_llm_for_answer": False,
    }
