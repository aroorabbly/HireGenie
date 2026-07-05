from pydantic import BaseModel, Field
from typing import Optional


class JobDescription(BaseModel):
    id: str = Field(..., description="Unique identifier for the job description")
    raw_text: str = Field(..., description="Original raw text of the JD")
    role_title: str = Field(..., description="Job title/role name")
    required_skills: list[str] = Field(default_factory=list, description="Must-have skills")
    nice_to_have_skills: list[str] = Field(default_factory=list, description="Optional/preferred skills")
    min_experience_years: float = Field(..., description="Minimum years of experience required")
    max_experience_years: Optional[float] = Field(None, description="Maximum years of experience (optional)")
    responsibilities: list[str] = Field(default_factory=list, description="Key job responsibilities")
    location: Optional[str] = Field(None, description="Job location (remote/city/country)")

    model_config = {"json_schema_extra": {
        "example": {
            "id": "jd-001",
            "raw_text": "We are looking for a Backend Engineer...",
            "role_title": "Backend Engineer",
            "required_skills": ["Python", "FastAPI", "PostgreSQL", "AWS"],
            "nice_to_have_skills": ["Docker", "Kubernetes"],
            "min_experience_years": 3.0,
            "max_experience_years": 5.0,
            "responsibilities": ["Design RESTful APIs", "Maintain cloud infrastructure"],
            "location": "Remote"
        }
    }}
