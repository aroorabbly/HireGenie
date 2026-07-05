# DECISIONS.md — Engineering Decisions & Spec Deviations

All decisions that deviate from, extend, or clarify the spec are documented here.

---

## 1. Response Format: Synchronous JSON (not SSE)

**Spec says:** SSE preferred, plain request/response JSON is an acceptable fallback.

**Decision:** Implemented plain synchronous JSON response for `POST /query`.

**Reason:** 
- Hackathon time constraints. SSE requires client-side EventSource handling, reconnection logic, and backend streaming architecture.
- The spec explicitly calls plain JSON an "acceptable fallback" and says "note the tradeoff in DECISIONS.md."
- All agent responses are fast enough (< 10s for typical queries) that streaming doesn't add meaningful UX value for the demo.
- **Tradeoff:** Long SCREEN queries (generating LLM justifications for 5+ candidates) may feel slow without streaming. In production, SSE would show progressive score cards as each justification streams in.

---

## 2. Model Names

**Spec says:** Use one small/cheap model for routing + one capable model for generation.

**Decision:** 
- Routing model: `claude-haiku-4-5` (cheapest, fastest — only used for LLM-fallback routing classification)
- Generation model: `claude-sonnet-4-5` (capable — used for extraction, justification, generation)

**Reason:** These are the current Anthropic model names at time of build. Both configurable via `.env`.

---

## 3. In-Memory Session Store (not persistent database)

**Spec says:** "Stores in memory/session store" for JD and resumes.

**Decision:** All state (JD store, resume store, pending shortlists, finalized shortlists) is Python module-level dicts — fully in-memory, lost on server restart.

**Reason:** 
- Spec explicitly allows in-memory storage.
- ChromaDB handles vector persistence to disk; structured Resume/JD data is re-parsed on each server start.
- For hackathon: use `POST /jd/upload/sample` and `POST /resumes/upload/sample` to quickly reload after restart.
- **Tradeoff:** Production would use PostgreSQL/Redis for structured data persistence.

---

## 4. JD Endpoint Naming

**Spec says:** `POST /jd/upload` accepts "raw text or .txt file".

**Decision:** Two separate endpoints:
- `POST /jd/upload` — accepts JSON body `{ "raw_text": "..." }` (primary)
- `POST /jd/upload/file` — accepts multipart file upload

**Reason:** FastAPI handles JSON body and multipart file upload via different request types and cannot cleanly merge them in one endpoint without content-type detection complexity. Splitting is cleaner and more RESTful.

---

## 5. Fast-Path Routing Includes INGEST and LIVE_LOOKUP

**Spec says:** Fast-path fallback for "obvious cases (e.g. query starts with 'how many')."

**Decision:** Extended fast-path to cover all 5 intent types, not just COUNT.

**Reason:** 
- Reduces LLM calls for obvious cases like "rewrite this JD" (clearly GENERATE), "salary for Python engineer" (clearly LIVE_LOOKUP).
- Makes the demo faster and cheaper.
- Fast-path is still logged with `(matched fast-path, no LLM call)` so judges can see it.
- LLM routing classifier is still called for all ambiguous queries.

---

## 6. `ingest_resumes_from_dir` Uses File Glob, Not Folder Upload

**Spec says:** `POST /resumes/upload` accepts "a folder/batch of .txt files".

**Decision:** 
- Added `POST /resumes/upload/sample` that loads the built-in 15 resumes from `backend/app/data/resumes/`
- `POST /resumes/upload` accepts `multipart/form-data` with multiple file fields

**Reason:** Browsers cannot upload directories directly. "Folder upload" in a web context means selecting multiple files. The sample endpoint is the fast-path for demo purposes.

---

## 7. Test Isolation: Module-Level Store Access

**Spec says:** Tests must assert COUNT never triggers LLM calls (mock/spy assertion).

**Decision:** Tests directly import and mutate the module-level `_resume_store` and `_jd_store` dicts in `ingest_handler.py` for setup/teardown.

**Reason:** 
- Cleaner than dependency injection for this scope.
- `autouse` fixtures handle cleanup.
- **Tradeoff:** Tests are coupled to internal implementation details. In production, would use proper DI or a repository pattern.

---

## 8. Embedding Text Construction

**Spec says:** "Embed each resume's `raw_text` (or a concatenation of skills+experience+projects)."

**Decision:** Use the concatenation approach: `name + skills + experience + projects[:3] + education`.

**Reason:** 
- Raw text contains filler words, formatting noise, and contact info that dilute the semantic signal.
- Skills + projects is a more information-dense representation for retrieval.
- Reduces token count → faster embedding.

---

## 9. Score Computation: Weighted Jaccard + Experience Fit

**Spec says:** "Deterministic match_score from skill-set overlap (e.g. weighted Jaccard on required_skills vs candidate.skills, plus experience-year fit)."

**Decision:** Implemented exactly as specified:
- Skill component: weighted Jaccard (intersection/union of required_skills vs candidate.skills), case-insensitive
- Experience component: graduated score (perfect fit = 1.0, under-minimum = penalty, overqualified = small penalty)
- Combined: `SKILL_WEIGHT (0.7) * jaccard + EXPERIENCE_WEIGHT (0.3) * experience_fit`
- Configurable weights via `.env`

---

## 10. Confirmation Flow: In-Memory Pending Store

**Spec says:** Shortlist confirmation must block finalization until explicit yes/confirm.

**Decision:** 
- API: `POST /query` with SCREEN intent returns `requires_confirmation: true` + `session_id`
- Client calls `POST /shortlist/confirm` with `session_id` + `confirmed: true/false`
- In-memory `_pending_shortlists` dict holds the state between these two API calls
- CLI: synchronous `y/n` prompt blocks immediately

**Reason:** Simple, explicit, and inspectable. No session middleware or auth needed.
