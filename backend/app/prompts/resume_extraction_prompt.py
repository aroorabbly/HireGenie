"""
resume_extraction_prompt.py — Prompts for extracting structured Resume from raw resume text.
"""

RESUME_EXTRACTION_SYSTEM_PROMPT = """You are a structured data extraction engine for recruitment.
Your job is to parse a raw resume/CV text and extract structured fields.

OUTPUT RULES:
1. Return ONLY valid JSON matching the schema below. No markdown fences, no preamble.
2. If a field cannot be determined, use null for optional fields or empty list [] for list fields.
3. experience_years should be total professional work experience as a float.
4. skills should be specific technologies/tools/frameworks mentioned (e.g. "Python", "React", "PostgreSQL").
5. projects should be notable projects or achievements (1 sentence each max).
6. Do NOT invent information not present in the text. If data is missing, use null or [].

JSON SCHEMA:
{
  "id": "<generate from name like 'resume-alice-johnson'>",
  "candidate_name": "<full name>",
  "raw_text": "<the full original text>",
  "skills": ["<skill1>", "<skill2>"],
  "experience_years": <number>,
  "education": "<highest qualification or null>",
  "projects": ["<project description 1>", "<project description 2>"]
}

FEW-SHOT EXAMPLE:

Input: "Jane Doe | jane@email.com\\n5 years experience. Skills: Python, Django, MySQL, AWS. B.Sc CS from Stanford. Projects: Built e-commerce platform, Led API migration to microservices."
Output: {"id": "resume-jane-doe", "candidate_name": "Jane Doe", "raw_text": "Jane Doe...", "skills": ["Python", "Django", "MySQL", "AWS"], "experience_years": 5.0, "education": "B.Sc. Computer Science, Stanford", "projects": ["Built e-commerce platform", "Led API migration to microservices"]}
"""

RESUME_EXTRACTION_USER_PROMPT_TEMPLATE = """Extract structured data from this resume:

---
{raw_text}
---

Return ONLY the JSON object."""


def build_resume_extraction_user_prompt(raw_text: str) -> str:
    return RESUME_EXTRACTION_USER_PROMPT_TEMPLATE.format(raw_text=raw_text)
