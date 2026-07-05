"""
cli.py — Interactive terminal REPL for the Recruitment AI Agent.

Run: python -m app.cli
Or:  python app/cli.py

This is the PRIMARY demo path. The full agent runs here with zero frontend or server needed.
Every query shows a [ROUTER] log line. Confirmation prompts y/n for shortlists.
"""
import sys
import uuid
import logging
from pathlib import Path

# Configure logging before importing anything else
logging.basicConfig(
    level=logging.WARNING,  # Suppress noisy library logs
    format="%(levelname)s | %(name)s | %(message)s",
)
# Keep our own modules at INFO
for mod in ["app.agent", "app.services"]:
    logging.getLogger(mod).setLevel(logging.INFO)

from app.config import validate_config, SAMPLE_JD_PATH, RESUMES_DIR, DATA_DIR
from app.agent.router import get_router
from app.agent.ingest_handler import ingest_jd, ingest_resumes_from_dir, get_resume_store, get_current_jd
from app.agent.count_handler import handle_count
from app.agent.screen_handler import handle_screen
from app.agent.generate_handler import handle_generate
from app.agent.live_lookup_handler import handle_live_lookup
from app.agent.confirmation import store_pending_shortlist, cli_confirm_shortlist

BANNER = """
╔══════════════════════════════════════════════════════════════╗
║        🤖  Recruitment AI Agent — Terminal Demo              ║
║        Built for Hackathon | All reasoning is logged         ║
╚══════════════════════════════════════════════════════════════╝

Intent routing is explicit and logged as:
  [ROUTER] query="..." -> intent=COUNT (matched fast-path, no LLM call)
  [ROUTER] query="..." -> intent=SCREEN (LLM classifier)

Commands:
  load jd           — Load the sample job description
  load resumes      — Load all 15 sample resumes  
  load all          — Load JD + resumes (quickstart)
  status            — Show current session state
  help              — Show this help
  quit / exit       — Exit

Or just type any recruiter query and press Enter.
"""

HELP_EXAMPLES = """
Try these example queries:
  "how many applicants do we have?"                    → COUNT (no LLM)
  "how many have 3+ years of experience?"              → COUNT (no LLM)
  "get me the top 5 candidates"                        → SCREEN (RAG + scoring)
  "who are the best matches for the role?"             → SCREEN
  "rewrite this JD for a startup"                      → GENERATE (JD rewrite)
  "generate interview questions for Alice Chen"        → GENERATE (gap-based questions)
  "what's the salary range for a Python backend engineer?" → LIVE_LOOKUP (Tavily)
  "what skills are trending for backend roles in 2025?"   → LIVE_LOOKUP (Tavily)
"""


def print_separator():
    print("\n" + "─" * 64)


def print_response(intent: str, used_llm: bool, response, data=None, sources=None):
    """Pretty-print an agent response."""
    llm_badge = "🔮 LLM" if used_llm else "⚡ NO LLM"
    print(f"\n[{intent}] {llm_badge}")
    print_separator()

    if isinstance(response, str):
        print(response)
    elif isinstance(response, (list, dict)):
        import json
        print(json.dumps(response, indent=2))

    # Print score results if present
    if data and isinstance(data, list):
        print("\n📊 Candidate Rankings:")
        for i, r in enumerate(data, 1):
            name = r.get("candidate_name", "Unknown")
            score = r.get("match_score", 0)
            matched = r.get("matched_skills", [])
            missing = r.get("missing_skills", [])
            just = r.get("justification", "")
            print(f"\n  {i}. {name} — {score:.1f}/100")
            if matched:
                print(f"     ✓ Matched: {', '.join(matched[:4])}")
            if missing:
                print(f"     ✗ Missing: {', '.join(missing[:4])}")
            if just:
                print(f"     📝 {just[:200]}")

    # Print sources if present
    if sources:
        print("\n🔗 Sources (from live web search):")
        for s in sources[:3]:
            print(f"  • {s.get('title', 'N/A')}: {s.get('url', '')}")

    print_separator()


def dispatch_query(query: str, router) -> None:
    """Route a query to the correct handler and print the result."""
    decision = router.classify_intent(query)
    intent = decision.intent

    if intent == "INGEST":
        print(f"\n[INGEST] Use 'load jd' or 'load resumes' commands to load data interactively.")
        print("Or provide a file path: 'load /path/to/file.txt'")

    elif intent == "COUNT":
        result = handle_count(query)
        print_response(
            intent="COUNT",
            used_llm=False,
            response=result["response"],
        )

    elif intent == "SCREEN":
        current_jd = get_current_jd()
        if not current_jd:
            print("\n⚠️  No JD loaded. Run 'load jd' first.")
            return
        resume_store = get_resume_store()
        if not resume_store:
            print("\n⚠️  No resumes loaded. Run 'load resumes' first.")
            return

        print(f"\n[SCREEN] Starting RAG retrieval + deterministic scoring...")
        result = handle_screen(query)
        results_data = result.get("results", [])

        print_response(
            intent="SCREEN",
            used_llm=result.get("used_llm_for_answer", True),
            response=result["response"],
            data=results_data,
        )

        # Confirmation gate
        if result.get("requires_confirmation") and results_data:
            session_id = str(uuid.uuid4())[:8]
            store_pending_shortlist(
                session_id=session_id,
                candidate_ids=result.get("pending_shortlist", []),
                score_results=results_data,
                jd_id=current_jd.id if current_jd else None,
            )
            cli_confirm_shortlist(session_id, results_data)

    elif intent == "GENERATE":
        result = handle_generate(query)
        print_response(
            intent="GENERATE",
            used_llm=result.get("used_llm_for_answer", True),
            response=result["response"],
        )

    elif intent == "LIVE_LOOKUP":
        print(f"\n[LIVE_LOOKUP] Routing to Tavily web search — this is NOT the vector store...")
        result = handle_live_lookup(query)
        print_response(
            intent="LIVE_LOOKUP",
            used_llm=result.get("used_llm_for_answer", True),
            response=result["response"],
            sources=result.get("sources", []),
        )

    else:
        print(f"\n❓ [UNKNOWN] Could not classify query. Try rephrasing or type 'help'.")


def load_jd_interactive():
    """Load the sample JD."""
    if not SAMPLE_JD_PATH.exists():
        print(f"⚠️  Sample JD not found at {SAMPLE_JD_PATH}")
        return
    print(f"\n[INGEST] Loading JD from {SAMPLE_JD_PATH}...")
    try:
        raw_text = SAMPLE_JD_PATH.read_text(encoding="utf-8")
        jd = ingest_jd(raw_text)
        print(f"✅ JD loaded: '{jd.role_title}'")
        print(f"   Required skills: {', '.join(jd.required_skills)}")
        print(f"   Experience: {jd.min_experience_years}–{jd.max_experience_years or 'open'} years")
    except Exception as e:
        print(f"❌ Failed to load JD: {e}")


def load_resumes_interactive():
    """Load all sample resumes."""
    if not RESUMES_DIR.exists():
        print(f"⚠️  Resumes directory not found at {RESUMES_DIR}")
        return
    print(f"\n[INGEST] Loading resumes from {RESUMES_DIR}...")
    print("   (This may take a few minutes — each resume is parsed by LLM then embedded locally)")
    try:
        resumes = ingest_resumes_from_dir(RESUMES_DIR)
        print(f"\n✅ Loaded {len(resumes)} resumes:")
        for r in resumes:
            print(f"   • {r.candidate_name} ({r.experience_years} yrs) — {', '.join(r.skills[:3])}")
    except Exception as e:
        print(f"❌ Failed to load resumes: {e}")


def show_status():
    """Print current session state."""
    jd = get_current_jd()
    resumes = get_resume_store()
    print(f"\n📋 Session Status:")
    print(f"   JD: {'✅ ' + jd.role_title if jd else '❌ Not loaded'}")
    print(f"   Resumes: {len(resumes)} loaded" + (f" ({', '.join(list(r.candidate_name for r in list(resumes.values())[:3]))}...)" if resumes else ""))


def main():
    print(BANNER)

    # Validate config
    warnings = validate_config()
    if warnings:
        print("⚠️  Configuration warnings:")
        for w in warnings:
            print(f"   • {w}")
        print()

    router = get_router()
    print("Type a query or command. Press Ctrl+C to exit.\n")

    while True:
        try:
            user_input = input("recruiter> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nGoodbye! 👋")
            sys.exit(0)

        if not user_input:
            continue

        cmd = user_input.lower()

        if cmd in ("quit", "exit", "q"):
            print("Goodbye! 👋")
            sys.exit(0)
        elif cmd == "help":
            print(HELP_EXAMPLES)
        elif cmd == "status":
            show_status()
        elif cmd in ("load jd", "load jd."):
            load_jd_interactive()
        elif cmd in ("load resumes", "load resume"):
            load_resumes_interactive()
        elif cmd in ("load all", "load"):
            load_jd_interactive()
            load_resumes_interactive()
        elif cmd.startswith("load ") and len(cmd) > 5:
            # Custom file path
            file_path = Path(user_input[5:].strip())
            if file_path.exists() and file_path.suffix == ".txt":
                try:
                    raw = file_path.read_text(encoding="utf-8")
                    jd = ingest_jd(raw)
                    print(f"✅ Loaded JD: '{jd.role_title}'")
                except Exception as e:
                    print(f"❌ Failed: {e}")
            else:
                print(f"⚠️  File not found or not a .txt file: {file_path}")
        else:
            # Route as a recruiter query
            try:
                dispatch_query(user_input, router)
            except Exception as e:
                print(f"\n❌ Error processing query: {e}")
                import traceback
                traceback.print_exc()


if __name__ == "__main__":
    main()
