from pydantic import BaseModel, Field
from typing import Literal, Optional


class ScoreResult(BaseModel):
    candidate_id: str = Field(..., description="Resume ID of the candidate")
    candidate_name: str = Field(..., description="Full name of the candidate")
    match_score: float = Field(..., ge=0, le=100, description="Match score 0-100")
    matched_skills: list[str] = Field(default_factory=list, description="Skills candidate has that JD requires")
    missing_skills: list[str] = Field(default_factory=list, description="Skills JD requires that candidate lacks")
    justification: str = Field(..., description="LLM-generated grounded justification for the score")

    model_config = {"json_schema_extra": {
        "example": {
            "candidate_id": "resume-001",
            "candidate_name": "Alice Johnson",
            "match_score": 87.5,
            "matched_skills": ["Python", "FastAPI", "PostgreSQL"],
            "missing_skills": ["AWS"],
            "justification": "Alice matches 3 of 4 required skills. Her 5 years of experience exceeds the minimum. The only gap is AWS experience."
        }
    }}


class RouterDecision(BaseModel):
    query: str = Field(..., description="The original recruiter query")
    intent: Literal["INGEST", "COUNT", "SCREEN", "GENERATE", "LIVE_LOOKUP", "UNKNOWN"] = Field(
        ..., description="Classified intent of the query"
    )
    matched_fast_path: bool = Field(..., description="True if fast-path regex matched (no LLM for classification)")
    reasoning: str = Field(..., description="Explanation of why this intent was chosen")

    model_config = {"json_schema_extra": {
        "example": {
            "query": "how many applicants do we have?",
            "intent": "COUNT",
            "matched_fast_path": True,
            "reasoning": "Query starts with 'how many' — fast-path COUNT rule matched, no LLM call needed."
        }
    }}


class QueryResponse(BaseModel):
    intent: Literal["INGEST", "COUNT", "SCREEN", "GENERATE", "LIVE_LOOKUP", "UNKNOWN"]
    used_llm_for_answer: bool = Field(..., description="Whether LLM was used to generate the core answer")
    response: str | dict | list = Field(..., description="The agent's response to the query")
    requires_confirmation: bool = Field(default=False, description="Whether user must confirm before action is finalized")
    router_decision: RouterDecision = Field(..., description="Details of routing decision")
    data: Optional[dict | list] = Field(None, description="Structured data payload (e.g. list[ScoreResult])")


class ShortlistConfirmRequest(BaseModel):
    session_id: str = Field(..., description="Session ID of the pending shortlist")
    confirmed: bool = Field(..., description="True to finalize, False to reject")
