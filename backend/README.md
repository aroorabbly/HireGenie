# Recruitment AI Agent — Backend

## Quickstart (CLI Demo — no server, no frontend needed)

```bash
cd backend

# 1. Install dependencies
pip install -r requirements.txt

# 2. Copy and fill in your API keys
cp .env.example .env
# Edit .env → add ANTHROPIC_API_KEY and TAVILY_API_KEY

# 3. Run the terminal demo
python -m app.cli
```

Inside the CLI, type:
```
load all                                        # Load sample JD + 15 resumes
how many applicants do we have?                # COUNT (no LLM)
how many have 3+ years experience?             # COUNT with filter
get me the top 5 candidates                    # SCREEN (RAG + scoring)
rewrite this JD for a startup                  # GENERATE
what's the salary for a Python backend engineer?  # LIVE_LOOKUP (Tavily)
```

Every query prints a `[ROUTER]` log line showing the routing decision.

---

## Quickstart (Full-Stack — FastAPI + React frontend)

```bash
# Terminal 1 — Backend API
cd backend
pip install -r requirements.txt
cp .env.example .env   # fill in keys
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## Run Tests

```bash
cd backend
python -m pytest tests/ -v
```

Key test: `tests/test_router.py::TestCountFastPath::test_count_zero_llm_calls` — asserts COUNT queries make **zero** LLM calls.

---

## Architecture

```
backend/app/
├── agent/
│   ├── router.py          # IntentRouter: fast-path regex → LLM fallback
│   ├── ingest_handler.py  # JD + resume parsing via LLM, retry on failure
│   ├── count_handler.py   # Pure Python counting — ZERO LLM calls
│   ├── screen_handler.py  # RAG + deterministic Jaccard scoring + LLM justification
│   ├── generate_handler.py # JD rewrite + interview questions (grounded LLM)
│   ├── live_lookup_handler.py # Tavily search + LLM summary (NOT RAG)
│   └── confirmation.py    # Pending shortlist gate
├── services/
│   ├── llm_client.py      # AnthropicClient (swappable interface)
│   ├── embeddings.py      # sentence-transformers local embeddings
│   ├── vector_store.py    # ChromaDB local vector store
│   └── web_search.py      # Tavily client (swappable interface)
├── prompts/               # All prompts as constants (tunable for demo)
├── models/                # Pydantic v2 models
├── config.py              # .env loader
├── main.py                # FastAPI routes
└── cli.py                 # Terminal REPL
```

## Intent Routing Flow

```
Query → IntentRouter
  │
  ├─ Fast-path regex match? → (no LLM) → COUNT / INGEST / LIVE_LOOKUP / GENERATE / SCREEN
  │
  └─ No match → LLM classifier (cheap routing model) → intent → handler
       │
       ├─ COUNT   → pure Python count (ZERO LLM)
       ├─ SCREEN  → ChromaDB RAG → Jaccard score → LLM justification only
       ├─ GENERATE → LLM grounded in structured JD/resume fields
       ├─ LIVE_LOOKUP → Tavily web search → LLM summary
       └─ INGEST  → LLM extraction → Pydantic validation → embed into ChromaDB
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| POST | /jd/upload | Upload raw JD text |
| POST | /jd/upload/sample | Load built-in sample JD |
| POST | /resumes/upload | Upload multiple .txt resume files |
| POST | /resumes/upload/sample | Load all 15 built-in sample resumes |
| POST | /query | Main agent endpoint — routes to correct handler |
| POST | /shortlist/confirm | Confirm or reject a pending shortlist |
| GET | /session/status | Current session state |
