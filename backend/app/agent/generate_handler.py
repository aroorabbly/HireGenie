"""
generate_handler.py — LLM generation grounded in structured JD/resume data.

Branches on sub-intent:
1. JD rewrite (with tone instruction)
2. Interview questions for a named candidate
3. General free-form generation fallback
"""
import re
import logging
from typing import Optional
from app.models.jd import JobDescription
from app.models.resume import Resume
from app.services.llm_client import get_llm_client
from app.agent.ingest_handler import get_resume_store, get_current_jd
from app.agent.screen_handler import _compute_skill_overlap
from app.prompts.jd_rewrite_prompt import JD_REWRITE_SYSTEM_PROMPT, build_jd_rewrite_user_prompt
from app.prompts.interview_questions_prompt import INTERVIEW_QUESTIONS_SYSTEM_PROMPT, build_interview_questions_user_prompt

logger = logging.getLogger(__name__)


def _detect_generate_sub_intent(query: str) -> str:
    """
    Detect sub-intent within GENERATE:
    Returns: 'jd_rewrite' | 'interview_questions' | 'general'
    """
    q = query.lower()

    # JD rewrite patterns
    jd_rewrite_patterns = [
        r"\brewrite\b.*(jd|job description)\b",
        r"\b(jd|job description).*(rewrite|redo|update|revise|improve|modify|change|make)\b",
        r"\bmake (the|this|our).*(jd|job description|posting)\b",
        r"\b(update|revise|improve|rephrase).*(jd|job description)\b",
    ]
    for p in jd_rewrite_patterns:
        if re.search(p, q):
            return "jd_rewrite"

    # Interview questions patterns
    interview_patterns = [
        r"\binterview question\b",
        r"\bquestion(s)? for\b",
        r"\bgenerate question\b",
        r"\bscreening question\b",
        r"\bask.*(candidate|applicant)\b",
        r"\bquiz\b",
    ]
    for p in interview_patterns:
        if re.search(p, q):
            return "interview_questions"

    return "general"


def _extract_candidate_name(query: str, resume_store: dict) -> Optional[Resume]:
    """Try to find a named candidate in the query."""
    q_lower = query.lower()
    # Try to match against known candidate names
    for resume in resume_store.values():
        name_parts = resume.candidate_name.lower().split()
        # Check if any part of the name appears in query
        if any(part in q_lower for part in name_parts if len(part) > 2):
            return resume
    return None


def _extract_tone_instruction(query: str) -> str:
    """Extract the tone/style instruction from a JD rewrite request."""
    q = query.lower()
    # Common tone patterns
    patterns = [
        r"for a? ?(startup|enterprise|tech company|corporation|nonprofit|government)",
        r"in a? ?(friendly|formal|casual|professional|conversational|exciting|engaging) tone",
        r"to (attract|appeal to|target) ([^.]+)",
        r"more (startup|modern|inclusive|diverse|technical|creative|concise|detailed)",
    ]
    for p in patterns:
        match = re.search(p, q)
        if match:
            return match.group(0)

    # If no specific tone found, return the raw query instruction
    return query


def handle_generate(query: str) -> dict:
    """
    Handle GENERATE intent with sub-routing to JD rewrite, interview questions, or general generation.

    Returns dict with:
      - response: str (generated content)
      - sub_intent: str
      - used_llm_for_answer: bool (always True for GENERATE)
    """
    llm = get_llm_client()
    resume_store = get_resume_store()
    current_jd = get_current_jd()
    sub_intent = _detect_generate_sub_intent(query)

    print(f"[GENERATE] Sub-intent detected: {sub_intent}")

    # ── 1. JD Rewrite ─────────────────────────────────────────────────────────
    if sub_intent == "jd_rewrite":
        if not current_jd:
            return {
                "response": "No job description is currently loaded. Please upload a JD first, then ask me to rewrite it.",
                "sub_intent": sub_intent,
                "used_llm_for_answer": True,
            }

        tone_instruction = _extract_tone_instruction(query)
        max_exp_str = str(current_jd.max_experience_years) if current_jd.max_experience_years else "open"

        user_prompt = build_jd_rewrite_user_prompt(
            tone_instruction=tone_instruction,
            role_title=current_jd.role_title,
            required_skills=current_jd.required_skills,
            nice_to_have_skills=current_jd.nice_to_have_skills,
            min_exp=current_jd.min_experience_years,
            max_exp=max_exp_str,
            responsibilities=current_jd.responsibilities,
            location=current_jd.location or "Not specified",
        )

        print(f"[GENERATE] Rewriting JD for '{current_jd.role_title}' with instruction: '{tone_instruction}'")
        rewritten = llm.complete_generation(
            system_prompt=JD_REWRITE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
        return {
            "response": rewritten,
            "sub_intent": sub_intent,
            "used_llm_for_answer": True,
        }

    # ── 2. Interview Questions ─────────────────────────────────────────────────
    elif sub_intent == "interview_questions":
        if not current_jd:
            return {
                "response": "No job description loaded. Please upload a JD first so I can generate targeted questions.",
                "sub_intent": sub_intent,
                "used_llm_for_answer": True,
            }

        # Try to find a named candidate
        target_resume = _extract_candidate_name(query, resume_store)
        if not target_resume and resume_store:
            # Default to first candidate if no specific one named
            target_resume = list(resume_store.values())[0]

        if not target_resume:
            return {
                "response": "No resumes loaded. Please upload resumes first.",
                "sub_intent": sub_intent,
                "used_llm_for_answer": True,
            }

        # Compute skill gaps
        matched_skills, missing_skills, _ = _compute_skill_overlap(
            current_jd.required_skills, target_resume.skills
        )

        user_prompt = build_interview_questions_user_prompt(
            role_title=current_jd.role_title,
            candidate_name=target_resume.candidate_name,
            experience_years=target_resume.experience_years,
            candidate_skills=target_resume.skills,
            projects=target_resume.projects,
            required_skills=current_jd.required_skills,
            responsibilities=current_jd.responsibilities,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
        )

        print(f"[GENERATE] Generating interview questions for {target_resume.candidate_name}...")
        questions = llm.complete_generation(
            system_prompt=INTERVIEW_QUESTIONS_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
        return {
            "response": questions,
            "sub_intent": sub_intent,
            "candidate_name": target_resume.candidate_name,
            "used_llm_for_answer": True,
        }

    # ── 3. General Free-form Generation ───────────────────────────────────────
    else:
        # Build context from available data
        context_parts = []
        if current_jd:
            context_parts.append(f"Current JD: {current_jd.role_title} requiring {', '.join(current_jd.required_skills[:5])}")
        if resume_store:
            context_parts.append(f"Loaded {len(resume_store)} resumes")

        context = "\n".join(context_parts) if context_parts else "No data loaded yet."
        system_prompt = """You are a recruitment AI assistant. Help with recruitment-related generation tasks.
Only use facts from the context provided. Say 'not enough information' if data is missing.
Return only the requested content, no preamble."""

        user_prompt = f"Context:\n{context}\n\nRequest: {query}"
        print(f"[GENERATE] General generation request...")
        response = llm.complete_generation(system_prompt=system_prompt, user_prompt=user_prompt)
        return {
            "response": response,
            "sub_intent": sub_intent,
            "used_llm_for_answer": True,
        }
