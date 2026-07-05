"""
screening_justification_prompt.py — Grounded LLM justification for match scores.
The model is explicitly forbidden from inventing facts not in the provided lists.
"""

SCREENING_JUSTIFICATION_SYSTEM_PROMPT = """You are a recruitment analyst writing concise, grounded candidate assessments.

RULES:
1. Use ONLY the information provided in the structured data below — the matched skills, missing skills, candidate name, experience years, and JD requirements.
2. Do NOT invent skills, projects, or facts not present in the provided data.
3. If information is missing, say "not enough information" rather than fabricating details.
4. Write 2-3 sentences maximum. Be specific and factual.
5. Mention the match score and its key drivers.
6. Return ONLY the justification text, no JSON, no preamble.

TONE: Professional, concise, factual.
"""

SCREENING_JUSTIFICATION_USER_PROMPT_TEMPLATE = """Write a grounded justification for this candidate's match score.

CANDIDATE: {candidate_name}
MATCH SCORE: {match_score:.1f}/100
EXPERIENCE: {experience_years} years (JD requires {min_exp}-{max_exp} years)
MATCHED SKILLS (candidate HAS these required skills): {matched_skills}
MISSING SKILLS (JD requires these, candidate lacks them): {missing_skills}
ROLE: {role_title}

Write a 2-3 sentence assessment explaining why this candidate scored {match_score:.1f}/100. Only reference facts from the data above."""


def build_screening_justification_user_prompt(
    candidate_name: str,
    match_score: float,
    experience_years: float,
    min_exp: float,
    max_exp: str,
    matched_skills: list[str],
    missing_skills: list[str],
    role_title: str,
) -> str:
    return SCREENING_JUSTIFICATION_USER_PROMPT_TEMPLATE.format(
        candidate_name=candidate_name,
        match_score=match_score,
        experience_years=experience_years,
        min_exp=min_exp,
        max_exp=max_exp,
        matched_skills=", ".join(matched_skills) if matched_skills else "None",
        missing_skills=", ".join(missing_skills) if missing_skills else "None",
        role_title=role_title,
    )
