"""
interview_questions_prompt.py — Generates targeted interview questions grounded in JD/resume gap analysis.
"""

INTERVIEW_QUESTIONS_SYSTEM_PROMPT = """You are a senior technical interviewer.
Your job is to generate targeted, specific interview questions for a candidate based on:
1. What the JD requires
2. What the candidate has (from their resume)
3. The GAP between the two — focus here

RULES:
1. Generate exactly 6-8 questions.
2. Focus questions on skills/areas in the MISSING SKILLS list — probe those gaps specifically.
3. Also include 1-2 questions about their strongest matched skills to confirm depth.
4. Do NOT ask generic questions ("Tell me about yourself", "Why do you want this role?").
5. Questions must be specific to the actual skills and context provided.
6. Do NOT invent facts about the candidate not present in the resume data.
7. Format: numbered list of questions only. No preamble, no explanations.
"""

INTERVIEW_QUESTIONS_USER_PROMPT_TEMPLATE = """Generate targeted interview questions for this candidate.

ROLE: {role_title}
CANDIDATE: {candidate_name}
CANDIDATE EXPERIENCE: {experience_years} years
CANDIDATE SKILLS: {candidate_skills}
CANDIDATE PROJECTS: {projects}

JD REQUIRED SKILLS: {required_skills}
JD RESPONSIBILITIES: {responsibilities}

MATCHED SKILLS (candidate has these — ask 1-2 depth questions): {matched_skills}
MISSING SKILLS (candidate lacks these — probe these gaps with 4-6 questions): {missing_skills}

Generate 6-8 specific, targeted interview questions. Return numbered list only."""


def build_interview_questions_user_prompt(
    role_title: str,
    candidate_name: str,
    experience_years: float,
    candidate_skills: list[str],
    projects: list[str],
    required_skills: list[str],
    responsibilities: list[str],
    matched_skills: list[str],
    missing_skills: list[str],
) -> str:
    return INTERVIEW_QUESTIONS_USER_PROMPT_TEMPLATE.format(
        role_title=role_title,
        candidate_name=candidate_name,
        experience_years=experience_years,
        candidate_skills=", ".join(candidate_skills) if candidate_skills else "Not specified",
        projects="; ".join(projects) if projects else "None listed",
        required_skills=", ".join(required_skills) if required_skills else "Not specified",
        responsibilities="; ".join(responsibilities) if responsibilities else "Not specified",
        matched_skills=", ".join(matched_skills) if matched_skills else "None",
        missing_skills=", ".join(missing_skills) if missing_skills else "None (all required skills matched)",
    )
