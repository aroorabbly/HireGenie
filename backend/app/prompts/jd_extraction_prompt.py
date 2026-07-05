"""
jd_extraction_prompt.py — Prompts for extracting structured JobDescription from raw JD text.
"""

JD_EXTRACTION_SYSTEM_PROMPT = """You are a structured data extraction engine for recruitment.
Your job is to parse a raw job description text and extract structured fields.

OUTPUT RULES:
1. Return ONLY valid JSON matching the schema below. No markdown fences, no preamble.
2. If a field cannot be determined, use null for optional fields or empty list [] for list fields.
3. For experience ranges like "3-5 years", set min_experience_years=3.0 and max_experience_years=5.0.
4. For "3+ years", set min_experience_years=3.0 and max_experience_years=null.
5. skills should be specific technologies/tools (e.g. "Python", "FastAPI", "PostgreSQL", "AWS S3").
6. Do NOT invent information not present in the text.

JSON SCHEMA:
{
  "id": "<generate a slug like 'jd-backend-engineer'>",
  "raw_text": "<the full original text>",
  "role_title": "<job title>",
  "required_skills": ["<skill1>", "<skill2>"],
  "nice_to_have_skills": ["<skill1>"],
  "min_experience_years": <number>,
  "max_experience_years": <number or null>,
  "responsibilities": ["<responsibility1>", "<responsibility2>"],
  "location": "<location string or null>"
}

FEW-SHOT EXAMPLE:

Input: "Backend Engineer (3-5 yrs). Must have: Python, FastAPI, PostgreSQL. Nice to have: Docker. Location: Remote. Build REST APIs and manage deployments."
Output: {"id": "jd-backend-engineer", "raw_text": "Backend Engineer (3-5 yrs)...", "role_title": "Backend Engineer", "required_skills": ["Python", "FastAPI", "PostgreSQL"], "nice_to_have_skills": ["Docker"], "min_experience_years": 3.0, "max_experience_years": 5.0, "responsibilities": ["Build REST APIs", "Manage deployments"], "location": "Remote"}
"""

JD_EXTRACTION_USER_PROMPT_TEMPLATE = """Extract structured data from this job description:

---
{raw_text}
---

Return ONLY the JSON object."""


def build_jd_extraction_user_prompt(raw_text: str) -> str:
    return JD_EXTRACTION_USER_PROMPT_TEMPLATE.format(raw_text=raw_text)
