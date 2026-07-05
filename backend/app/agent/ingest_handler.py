"""
ingest_handler.py — JD and resume parsing via LLM → Pydantic validation.

Retries once on parse failure before raising.
"""
import json
import uuid
import re
import logging
from typing import Optional
from pathlib import Path
from app.models.jd import JobDescription
from app.models.resume import Resume
from app.services.llm_client import get_llm_client
from app.services.vector_store import get_vector_store
from app.prompts.jd_extraction_prompt import JD_EXTRACTION_SYSTEM_PROMPT, build_jd_extraction_user_prompt
from app.prompts.resume_extraction_prompt import RESUME_EXTRACTION_SYSTEM_PROMPT, build_resume_extraction_user_prompt

logger = logging.getLogger(__name__)

# In-memory session stores
_jd_store: dict[str, JobDescription] = {}
_resume_store: dict[str, Resume] = {}


def get_jd_store() -> dict[str, JobDescription]:
    return _jd_store


def get_resume_store() -> dict[str, Resume]:
    return _resume_store


def _clean_llm_json(raw: str) -> str:
    """Strip markdown fences and trim whitespace from LLM JSON output."""
    clean = raw.strip()
    clean = re.sub(r'^```json\s*', '', clean)
    clean = re.sub(r'^```\s*', '', clean)
    clean = re.sub(r'\s*```$', '', clean)
    return clean.strip()


def parse_jd(raw_text: str, jd_id: Optional[str] = None) -> JobDescription:
    """
    Parse raw JD text into a structured JobDescription.
    Uses LLM extraction with one retry on JSON parse failure.
    """
    llm = get_llm_client()
    user_prompt = build_jd_extraction_user_prompt(raw_text)

    for attempt in range(2):
        try:
            raw_response = llm.complete_generation(
                system_prompt=JD_EXTRACTION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
            )
            cleaned = _clean_llm_json(raw_response)
            data = json.loads(cleaned)
            # Override id if provided
            if jd_id:
                data["id"] = jd_id
            elif "id" not in data or not data["id"]:
                data["id"] = f"jd-{uuid.uuid4().hex[:8]}"
            # Always preserve raw_text
            data["raw_text"] = raw_text
            jd = JobDescription.model_validate(data)
            logger.info(f"[INGEST] Parsed JD: '{jd.role_title}' (id={jd.id})")
            return jd
        except (json.JSONDecodeError, ValueError) as e:
            if attempt == 0:
                logger.warning(f"[INGEST] JD parse attempt {attempt+1} failed: {e}. Retrying...")
            else:
                raise ValueError(f"JD parsing failed after 2 attempts: {e}\nRaw LLM output: {raw_response[:300]}")


def parse_resume(raw_text: str, resume_id: Optional[str] = None) -> Resume:
    """
    Parse raw resume text into a structured Resume.
    Uses LLM extraction with one retry on JSON parse failure.
    """
    llm = get_llm_client()
    user_prompt = build_resume_extraction_user_prompt(raw_text)

    for attempt in range(2):
        try:
            raw_response = llm.complete_generation(
                system_prompt=RESUME_EXTRACTION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
            )
            cleaned = _clean_llm_json(raw_response)
            data = json.loads(cleaned)
            if resume_id:
                data["id"] = resume_id
            elif "id" not in data or not data["id"]:
                data["id"] = f"resume-{uuid.uuid4().hex[:8]}"
            data["raw_text"] = raw_text
            resume = Resume.model_validate(data)
            logger.info(f"[INGEST] Parsed resume: '{resume.candidate_name}' (id={resume.id})")
            return resume
        except (json.JSONDecodeError, ValueError) as e:
            if attempt == 0:
                logger.warning(f"[INGEST] Resume parse attempt {attempt+1} failed: {e}. Retrying...")
            else:
                raise ValueError(f"Resume parsing failed after 2 attempts: {e}\nRaw: {raw_response[:300]}")


def ingest_jd(raw_text: str) -> JobDescription:
    """Parse JD and store in session store."""
    jd = parse_jd(raw_text)
    _jd_store[jd.id] = jd
    print(f"[INGEST] JD stored: '{jd.role_title}' with {len(jd.required_skills)} required skills")
    return jd


def ingest_resume(raw_text: str, embed: bool = True) -> Resume:
    """Parse resume, store in session store, and embed into vector store."""
    resume = parse_resume(raw_text)
    _resume_store[resume.id] = resume

    if embed:
        # Build embedding text: skills + projects + experience summary
        embed_text = f"{resume.candidate_name}. Skills: {', '.join(resume.skills)}. "
        embed_text += f"Experience: {resume.experience_years} years. "
        if resume.projects:
            embed_text += f"Projects: {'; '.join(resume.projects[:3])}. "
        if resume.education:
            embed_text += f"Education: {resume.education}."

        metadata = {
            "candidate_name": resume.candidate_name,
            "experience_years": resume.experience_years,
            "education": resume.education or "",
            "skills": ", ".join(resume.skills),
        }
        get_vector_store().add_resume(resume.id, embed_text, metadata)
        print(f"[INGEST] Resume embedded: '{resume.candidate_name}' (id={resume.id})")

    return resume


def ingest_resumes_from_dir(directory: Path) -> list[Resume]:
    """Load and parse all .txt resumes from a directory."""
    resumes = []
    txt_files = sorted(directory.glob("*.txt"))
    print(f"[INGEST] Found {len(txt_files)} resume files in {directory}")

    for i, txt_file in enumerate(txt_files):
        try:
            raw_text = txt_file.read_text(encoding="utf-8")
            resume = ingest_resume(raw_text)
            resumes.append(resume)
            print(f"[INGEST] [{i+1}/{len(txt_files)}] Loaded: {resume.candidate_name}")
        except Exception as e:
            logger.error(f"[INGEST] Failed to parse {txt_file.name}: {e}")

    print(f"[INGEST] Completed: {len(resumes)}/{len(txt_files)} resumes loaded successfully")
    return resumes


def get_current_jd() -> Optional[JobDescription]:
    """Return the most recently ingested JD."""
    if not _jd_store:
        return None
    return list(_jd_store.values())[-1]



