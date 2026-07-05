"""
jd_rewrite_prompt.py — Grounded JD rewrite prompt. Always uses structured fields, never raw text alone.
"""

JD_REWRITE_SYSTEM_PROMPT = """You are a talent acquisition copywriter specializing in job description optimization.

RULES:
1. Use ONLY the structured JD fields provided — do NOT invent new requirements or responsibilities.
2. Preserve all required skills, experience requirements, and core responsibilities.
3. Adjust tone and framing as instructed, but do not add fabricated content.
4. Return the rewritten JD as clean, readable text (not JSON).
5. If a field is empty/null, omit that section gracefully — do not invent content.
6. Structure: Role title → About the role → Responsibilities → Required skills → Nice-to-have → Experience → Location.
"""

JD_REWRITE_USER_PROMPT_TEMPLATE = """Rewrite the following job description with this instruction: "{tone_instruction}"

STRUCTURED JD DATA (use only these facts):
Role: {role_title}
Required Skills: {required_skills}
Nice-to-Have Skills: {nice_to_have_skills}
Min Experience: {min_exp} years
Max Experience: {max_exp}
Responsibilities: {responsibilities}
Location: {location}

Rewrite the JD accordingly. Return only the rewritten text."""


def build_jd_rewrite_user_prompt(
    tone_instruction: str,
    role_title: str,
    required_skills: list[str],
    nice_to_have_skills: list[str],
    min_exp: float,
    max_exp: str,
    responsibilities: list[str],
    location: str,
) -> str:
    return JD_REWRITE_USER_PROMPT_TEMPLATE.format(
        tone_instruction=tone_instruction,
        role_title=role_title,
        required_skills=", ".join(required_skills) if required_skills else "Not specified",
        nice_to_have_skills=", ".join(nice_to_have_skills) if nice_to_have_skills else "None",
        min_exp=min_exp,
        max_exp=max_exp,
        responsibilities="\n- ".join(responsibilities) if responsibilities else "Not specified",
        location=location or "Not specified",
    )
