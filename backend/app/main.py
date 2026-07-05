"""
main.py — FastAPI application. Thin HTTP wrapper over the same agent handlers as CLI.
All intelligence stays in the agent layer — this file only handles HTTP concerns.
"""
import uuid
import logging
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import validate_config
from app.models.jd import JobDescription
from app.models.resume import Resume
from app.models.results import QueryResponse, RouterDecision, ShortlistConfirmRequest
from app.agent.router import get_router
from app.agent.ingest_handler import ingest_jd, ingest_resume, get_resume_store, get_current_jd, get_jd_store
from app.agent.count_handler import handle_count
from app.agent.screen_handler import handle_screen
from app.agent.generate_handler import handle_generate
from app.agent.live_lookup_handler import handle_live_lookup
from app.agent.confirmation import (
    store_pending_shortlist, confirm_shortlist, get_all_finalized_shortlists
)

logger = logging.getLogger(__name__)

# ── App Setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Recruitment AI Agent",
    description="Intelligent recruiter assistant with explicit intent routing",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Log config warnings on startup
@app.on_event("startup")
async def startup_event():
    warnings = validate_config()
    for w in warnings:
        logger.warning(f"Config: {w}")
    print("[API] Recruitment AI Agent started.")


# ── Request/Response Models ───────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str

class JDUploadRequest(BaseModel):
    raw_text: str


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    """Health check endpoint."""
    jd_store = get_jd_store()
    resume_store = get_resume_store()
    return {
        "status": "ok",
        "jd_loaded": len(jd_store),
        "resumes_loaded": len(resume_store),
    }


# ── JD Upload ─────────────────────────────────────────────────────────────────

@app.post("/jd/upload", response_model=JobDescription)
async def upload_jd_text(request: JDUploadRequest):
    """Upload raw JD text → parse into structured JobDescription."""
    if not request.raw_text.strip():
        raise HTTPException(status_code=400, detail="raw_text is required and cannot be empty")
    try:
        jd = ingest_jd(request.raw_text)
        return jd
    except Exception as e:
        logger.error(f"JD upload failed: {e}")
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/jd/upload/file", response_model=JobDescription)
async def upload_jd_file(file: UploadFile = File(...)):
    """Upload a .txt JD file → parse into structured JobDescription."""
    if not file.filename.endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only .txt files are supported")
    try:
        raw_text = (await file.read()).decode("utf-8")
        jd = ingest_jd(raw_text)
        return jd
    except Exception as e:
        logger.error(f"JD file upload failed: {e}")
        raise HTTPException(status_code=422, detail=str(e))


# ── Resumes Upload ────────────────────────────────────────────────────────────

@app.post("/resumes/upload", response_model=list[Resume])
async def upload_resumes(files: list[UploadFile] = File(...)):
    """Upload multiple resume .txt files → parse and embed each."""
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required")

    loaded = []
    errors = []
    for file in files:
        try:
            raw_text = (await file.read()).decode("utf-8")
            resume = ingest_resume(raw_text)
            loaded.append(resume)
        except Exception as e:
            errors.append({"file": file.filename, "error": str(e)})
            logger.error(f"Resume upload failed for {file.filename}: {e}")

    if not loaded and errors:
        raise HTTPException(status_code=422, detail={"message": "All resumes failed to parse", "errors": errors})

    return loaded


@app.post("/resumes/upload/sample")
async def upload_sample_resumes():
    """Load the 15 built-in sample resumes from the data directory."""
    from app.config import RESUMES_DIR
    from app.agent.ingest_handler import ingest_resumes_from_dir

    if not RESUMES_DIR.exists():
        raise HTTPException(status_code=404, detail=f"Sample resumes directory not found: {RESUMES_DIR}")

    resumes = ingest_resumes_from_dir(RESUMES_DIR)
    return {"loaded": len(resumes), "resumes": [r.model_dump() for r in resumes]}


@app.post("/jd/upload/sample", response_model=JobDescription)
async def upload_sample_jd():
    """Load the built-in sample JD."""
    from app.config import SAMPLE_JD_PATH
    if not SAMPLE_JD_PATH.exists():
        raise HTTPException(status_code=404, detail=f"Sample JD not found: {SAMPLE_JD_PATH}")
    raw_text = SAMPLE_JD_PATH.read_text(encoding="utf-8")
    return ingest_jd(raw_text)


# ── Query ─────────────────────────────────────────────────────────────────────

@app.post("/query")
async def query(request: QueryRequest):
    """
    Main agent endpoint. Routes query to correct handler.
    Response always includes: intent, used_llm_for_answer, response, requires_confirmation, router_decision.
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="query cannot be empty")

    router = get_router()
    decision = router.classify_intent(request.query)
    intent = decision.intent

    result = {
        "intent": intent,
        "used_llm_for_answer": False,
        "response": "",
        "requires_confirmation": False,
        "router_decision": decision.model_dump(),
        "data": None,
    }

    try:
        if intent == "INGEST":
            result["response"] = (
                "To load data, use POST /jd/upload or POST /resumes/upload endpoints. "
                "Or use POST /jd/upload/sample and POST /resumes/upload/sample to load built-in data."
            )
            result["used_llm_for_answer"] = False

        elif intent == "COUNT":
            handler_result = handle_count(request.query)
            result["response"] = handler_result["response"]
            result["used_llm_for_answer"] = False  # COUNT never uses LLM

        elif intent == "SCREEN":
            handler_result = handle_screen(request.query)
            results_data = handler_result.get("results", [])
            result["response"] = handler_result["response"]
            result["used_llm_for_answer"] = handler_result.get("used_llm_for_answer", True)
            result["requires_confirmation"] = handler_result.get("requires_confirmation", True)
            result["data"] = results_data

            # Store pending shortlist for confirmation
            if handler_result.get("requires_confirmation") and results_data:
                current_jd = get_current_jd()
                session_id = str(uuid.uuid4())
                store_pending_shortlist(
                    session_id=session_id,
                    candidate_ids=handler_result.get("pending_shortlist", []),
                    score_results=results_data,
                    jd_id=current_jd.id if current_jd else None,
                )
                result["session_id"] = session_id
                result["confirmation_message"] = f"Confirm this shortlist of {len(results_data)} candidates before finalizing? Use POST /shortlist/confirm with session_id='{session_id}'"

        elif intent == "GENERATE":
            handler_result = handle_generate(request.query)
            result["response"] = handler_result["response"]
            result["used_llm_for_answer"] = True
            if "sub_intent" in handler_result:
                result["sub_intent"] = handler_result["sub_intent"]

        elif intent == "LIVE_LOOKUP":
            handler_result = handle_live_lookup(request.query)
            result["response"] = handler_result["response"]
            result["used_llm_for_answer"] = handler_result.get("used_llm_for_answer", True)
            result["data"] = {"sources": handler_result.get("sources", []), "search_backend": "tavily_web_search"}

        else:  # UNKNOWN
            result["response"] = "I couldn't understand that query. Try asking about candidates, counts, JD rewrites, or salary data."
            result["used_llm_for_answer"] = False

    except Exception as e:
        logger.error(f"Query handler failed for intent={intent}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Handler error for intent={intent}: {str(e)}")

    return result


# ── Shortlist Confirmation ────────────────────────────────────────────────────

@app.post("/shortlist/confirm")
async def confirm_shortlist_endpoint(request: ShortlistConfirmRequest):
    """Confirm or reject a pending candidate shortlist."""
    result = confirm_shortlist(request.session_id, request.confirmed)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("message"))
    return result


@app.get("/shortlist/finalized")
async def get_finalized_shortlists():
    """Return all confirmed shortlists."""
    return {"shortlists": get_all_finalized_shortlists()}


# ── Session State ─────────────────────────────────────────────────────────────

@app.get("/session/status")
async def session_status():
    """Return current session state — loaded JD and resume count."""
    jd = get_current_jd()
    resumes = get_resume_store()
    return {
        "jd": jd.model_dump() if jd else None,
        "resume_count": len(resumes),
        "resume_names": [r.candidate_name for r in resumes.values()],
    }
