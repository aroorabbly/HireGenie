"""
screen_handler.py — RAG retrieval + deterministic scoring + grounded LLM justification.

Scoring flow:
1. Embed JD query vector → ChromaDB similarity search (top-k)
2. For each candidate: compute deterministic match_score in Python (weighted Jaccard + experience fit)
3. LLM writes grounded justification ONLY — score itself is deterministic, not LLM-generated
"""
import logging
from typing import Optional
from app.models.jd import JobDescription
from app.models.resume import Resume
from app.models.results import ScoreResult
from app.services.vector_store import get_vector_store
from app.services.llm_client import get_llm_client
from app.agent.ingest_handler import get_resume_store, get_current_jd
from app.prompts.screening_justification_prompt import (
    SCREENING_JUSTIFICATION_SYSTEM_PROMPT,
    build_screening_justification_user_prompt,
)
from app.config import SCREEN_TOP_K, SKILL_WEIGHT, EXPERIENCE_WEIGHT

logger = logging.getLogger(__name__)


def _compute_skill_overlap(jd_skills: list[str], candidate_skills: list[str]) -> tuple[list[str], list[str], float]:
    """
    Compute weighted Jaccard overlap between JD required skills and candidate skills.
    Returns (matched_skills, missing_skills, jaccard_score 0-1).
    Case-insensitive matching.
    """
    jd_lower = {s.lower(): s for s in jd_skills}
    cand_lower = {s.lower(): s for s in candidate_skills}

    matched_lower = set(jd_lower.keys()) & set(cand_lower.keys())
    missing_lower = set(jd_lower.keys()) - matched_lower

    matched_skills = [jd_lower[s] for s in matched_lower]
    missing_skills = [jd_lower[s] for s in missing_lower]

    # Jaccard: intersection / union
    union = set(jd_lower.keys()) | set(cand_lower.keys())
    jaccard = len(matched_lower) / len(union) if union else 0.0

    return matched_skills, missing_skills, jaccard


def _compute_experience_fit(
    candidate_exp: float,
    min_exp: float,
    max_exp: Optional[float],
) -> float:
    """
    Score experience fit as 0-1.
    - Perfect fit (within range): 1.0
    - Slightly under min: graduated penalty
    - Over max (overqualified): small penalty
    - Way under: scaled down
    """
    if candidate_exp >= min_exp:
        if max_exp is None or candidate_exp <= max_exp:
            return 1.0  # Perfect fit
        else:
            # Overqualified — small penalty
            overshoot = candidate_exp - max_exp
            return max(0.7, 1.0 - (overshoot * 0.05))
    else:
        # Under minimum — graduated penalty
        gap = min_exp - candidate_exp
        return max(0.0, 1.0 - (gap * 0.2))


def _compute_match_score(
    jd: JobDescription,
    resume: Resume,
) -> tuple[float, list[str], list[str]]:
    """
    Deterministic match score: SKILL_WEIGHT * skill_jaccard + EXPERIENCE_WEIGHT * experience_fit.
    Returns (score 0-100, matched_skills, missing_skills).
    No LLM involved.
    """
    matched_skills, missing_skills, jaccard = _compute_skill_overlap(
        jd.required_skills, resume.skills
    )
    exp_fit = _compute_experience_fit(
        resume.experience_years, jd.min_experience_years, jd.max_experience_years
    )

    raw_score = (SKILL_WEIGHT * jaccard) + (EXPERIENCE_WEIGHT * exp_fit)
    score = round(raw_score * 100, 1)

    return score, matched_skills, missing_skills


def _generate_justification(
    jd: JobDescription,
    resume: Resume,
    score: float,
    matched_skills: list[str],
    missing_skills: list[str],
) -> str:
    """LLM-generated justification grounded in structured data only."""
    max_exp_str = str(jd.max_experience_years) if jd.max_experience_years else "open"
    user_prompt = build_screening_justification_user_prompt(
        candidate_name=resume.candidate_name,
        match_score=score,
        experience_years=resume.experience_years,
        min_exp=jd.min_experience_years,
        max_exp=max_exp_str,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        role_title=jd.role_title,
    )
    llm = get_llm_client()
    return llm.complete_generation(
        system_prompt=SCREENING_JUSTIFICATION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )


def handle_screen(query: str, top_k: Optional[int] = None, jd: Optional[JobDescription] = None) -> dict:
    """
    Screen candidates against the JD using RAG + deterministic scoring + grounded justification.

    Returns dict with:
      - results: list[ScoreResult]
      - response: str (summary)
      - requires_confirmation: bool (always True for shortlist)
      - used_llm_for_answer: bool (True — LLM used for justification text only)
    """
    k = top_k or SCREEN_TOP_K
    active_jd = jd or get_current_jd()

    if not active_jd:
        return {
            "results": [],
            "response": "No job description loaded. Please upload a JD first before screening candidates.",
            "requires_confirmation": False,
            "used_llm_for_answer": False,
        }

    resume_store = get_resume_store()
    if not resume_store:
        return {
            "results": [],
            "response": "No resumes loaded. Please upload resumes first.",
            "requires_confirmation": False,
            "used_llm_for_answer": False,
        }

    print(f"[SCREEN] Querying ChromaDB for top-{k} candidates matching '{active_jd.role_title}'...")

    # 1. RAG retrieval — embed JD query and search ChromaDB
    query_text = f"{active_jd.role_title}. Skills: {', '.join(active_jd.required_skills)}. {' '.join(active_jd.responsibilities[:3])}"
    vector_store = get_vector_store()
    hits = vector_store.query(query_text, top_k=min(k * 2, len(resume_store)))  # Fetch extra, re-rank

    if not hits:
        # Fallback: score all resumes if vector store is empty
        print(f"[SCREEN] ChromaDB returned no results, falling back to scoring all resumes...")
        candidate_ids = list(resume_store.keys())
    else:
        candidate_ids = [hit["id"] for hit in hits]

    print(f"[SCREEN] Retrieved {len(candidate_ids)} candidates from RAG, computing deterministic scores...")

    # 2. Deterministic scoring for each retrieved candidate
    scored: list[ScoreResult] = []
    for cid in candidate_ids:
        resume = resume_store.get(cid)
        if not resume:
            continue

        score, matched, missing = _compute_match_score(active_jd, resume)

        # 3. LLM-generated justification (grounded)
        print(f"[SCREEN] Generating justification for {resume.candidate_name} (score={score})...")
        try:
            justification = _generate_justification(active_jd, resume, score, matched, missing)
        except Exception as e:
            logger.warning(f"[SCREEN] Justification generation failed for {resume.candidate_name}: {e}")
            justification = f"Score: {score}/100. Matched: {', '.join(matched) or 'None'}. Missing: {', '.join(missing) or 'None'}."

        scored.append(ScoreResult(
            candidate_id=cid,
            candidate_name=resume.candidate_name,
            match_score=score,
            matched_skills=matched,
            missing_skills=missing,
            justification=justification,
        ))

    # Sort by score descending, take top-k
    scored.sort(key=lambda r: r.match_score, reverse=True)
    top_results = scored[:k]

    summary = (
        f"Screened {len(scored)} candidates for '{active_jd.role_title}'. "
        f"Top {len(top_results)} results ranked by skill match + experience fit. "
        f"Scores computed deterministically — LLM used only for justification text."
    )
    print(f"[SCREEN] Done. Top candidate: {top_results[0].candidate_name} ({top_results[0].match_score}/100)")

    return {
        "results": [r.model_dump() for r in top_results],
        "response": summary,
        "requires_confirmation": True,
        "used_llm_for_answer": True,  # LLM used for justification text
        "pending_shortlist": [r.candidate_id for r in top_results],
    }
