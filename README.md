# RecruitGPT — AI Recruitment Agent

> Hackathon project: A full-stack AI recruitment agent with **explicit, inspectable intent routing**.

## 5-Command CLI Demo

```bash
cd recruit-gpt/backend
pip install -r requirements.txt
cp .env.example .env        # Add ANTHROPIC_API_KEY + TAVILY_API_KEY
python -m app.cli           # Start terminal REPL
# Inside CLI: type "load all" then ask recruiter questions
```

## 5-Command Full-Stack Demo

```bash
# Terminal 1
cd recruit-gpt/backend && pip install -r requirements.txt && cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Terminal 2
cd recruit-gpt/frontend && npm install && npm run dev
# Open http://localhost:5173
```

## What Makes This Different

Every query is **explicitly routed** to one of 5 handlers:

| Intent | Handler | LLM for answer? |
|--------|---------|----------------|
| `COUNT` | Pure Python counting | ❌ Never |
| `SCREEN` | RAG + deterministic Jaccard scoring | ❌ Score is deterministic; ✅ LLM for justification text only |
| `GENERATE` | Grounded LLM generation | ✅ Always, but grounded in structured fields |
| `LIVE_LOOKUP` | Tavily web search → LLM summary | ✅ Summarization only |
| `INGEST` | LLM structured extraction | ✅ Always |

**Every routing decision is logged**: `[ROUTER] query="...." -> intent=COUNT (matched fast-path, no LLM call)`

## Project Structure

```
recruit-gpt/
├── backend/         # Python — all AI intelligence lives here
│   ├── app/
│   │   ├── agent/   # Router + 5 intent handlers
│   │   ├── services/# LLM, embeddings, vector store, web search
│   │   ├── prompts/ # All prompts as tunable constants
│   │   ├── models/  # Pydantic v2 data models
│   │   ├── main.py  # FastAPI
│   │   └── cli.py   # Terminal REPL
│   └── tests/       # pytest with mock LLM spy assertions
├── frontend/        # React + Vite — thin display layer
│   └── src/
│       ├── api/     # fetch wrappers only — zero business logic
│       └── components/  # Chat UI + routing badges
└── DECISIONS.md     # All engineering decisions documented
```

## Requirements

- Python 3.11+
- Node.js 18+
- Active API Key for **Gemini** or **Groq** (set in `.env`), OR run offline with `LLM_PROVIDER=mock` (no API key required)
- Tavily API key (optional, for LIVE_LOOKUP web search)
- All other dependencies are free and local: `sentence-transformers`, `chromadb`


