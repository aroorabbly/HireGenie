from pydantic import BaseModel, Field
from typing import Optional


class Resume(BaseModel):
    id: str = Field(..., description="Unique identifier for the resume")
    candidate_name: str = Field(..., description="Full name of the candidate")
    raw_text: str = Field(..., description="Original raw text of the resume")
    skills: list[str] = Field(default_factory=list, description="Technical and soft skills listed")
    experience_years: float = Field(..., description="Total years of professional experience")
    education: Optional[str] = Field(None, description="Highest education qualification")
    projects: list[str] = Field(default_factory=list, description="Key projects or achievements")

    model_config = {"json_schema_extra": {
        "example": {
            "id": "resume-001",
            "candidate_name": "Alice Johnson",
            "raw_text": "Alice Johnson\n5 years experience...",
            "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            "experience_years": 5.0,
            "education": "B.Sc. Computer Science, MIT",
            "projects": ["Built microservices platform", "Led database migration to AWS RDS"]
        }
    }}
