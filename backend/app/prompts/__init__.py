from .router_prompt import ROUTER_SYSTEM_PROMPT, build_router_user_prompt
from .jd_extraction_prompt import JD_EXTRACTION_SYSTEM_PROMPT, build_jd_extraction_user_prompt
from .resume_extraction_prompt import RESUME_EXTRACTION_SYSTEM_PROMPT, build_resume_extraction_user_prompt
from .screening_justification_prompt import SCREENING_JUSTIFICATION_SYSTEM_PROMPT, build_screening_justification_user_prompt
from .jd_rewrite_prompt import JD_REWRITE_SYSTEM_PROMPT, build_jd_rewrite_user_prompt
from .interview_questions_prompt import INTERVIEW_QUESTIONS_SYSTEM_PROMPT, build_interview_questions_user_prompt
from .web_summary_prompt import WEB_SUMMARY_SYSTEM_PROMPT, build_web_summary_user_prompt

__all__ = [
    "ROUTER_SYSTEM_PROMPT", "build_router_user_prompt",
    "JD_EXTRACTION_SYSTEM_PROMPT", "build_jd_extraction_user_prompt",
    "RESUME_EXTRACTION_SYSTEM_PROMPT", "build_resume_extraction_user_prompt",
    "SCREENING_JUSTIFICATION_SYSTEM_PROMPT", "build_screening_justification_user_prompt",
    "JD_REWRITE_SYSTEM_PROMPT", "build_jd_rewrite_user_prompt",
    "INTERVIEW_QUESTIONS_SYSTEM_PROMPT", "build_interview_questions_user_prompt",
    "WEB_SUMMARY_SYSTEM_PROMPT", "build_web_summary_user_prompt",
]
