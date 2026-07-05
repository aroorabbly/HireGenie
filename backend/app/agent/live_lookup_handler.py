"""
live_lookup_handler.py — Tavily web search + LLM summarization.

This handler NEVER touches the vector store / ChromaDB.
It is an explicitly distinct code path from RAG/screening.
Log line: [ROUTER] -> LIVE_LOOKUP via Tavily (not RAG)
"""
import logging
from app.services.web_search import get_web_search_client
from app.services.llm_client import get_llm_client
from app.prompts.web_summary_prompt import WEB_SUMMARY_SYSTEM_PROMPT, build_web_summary_user_prompt
from app.agent.ingest_handler import get_current_jd
from app.config import TAVILY_MAX_RESULTS

logger = logging.getLogger(__name__)


def handle_live_lookup(query: str) -> dict:
    """
    Handle LIVE_LOOKUP intent via Tavily web search.

    NOTE: This handler does NOT touch ChromaDB/RAG. That distinction is logged explicitly.
    The answer comes from live web search results, not internal training data or vector store.

    Returns dict with:
      - response: str (LLM summary of search results)
      - sources: list[dict] (URLs cited)
      - used_llm_for_answer: bool (True — LLM summarizes search results)
      - search_backend: str (always 'tavily_web_search')
    """
    print(f"[LIVE_LOOKUP] Routing to Tavily web search (NOT RAG, NOT vector store)...")

    # Enrich query with JD context if available
    current_jd = get_current_jd()
    enriched_query = query
    if current_jd:
        # Add role context to make search more specific
        if current_jd.role_title.lower() not in query.lower():
            enriched_query = f"{query} for {current_jd.role_title} role"
        print(f"[LIVE_LOOKUP] Enriched query with JD context: '{enriched_query}'")

    # 1. Tavily web search
    web_client = get_web_search_client()
    try:
        search_results = web_client.search(enriched_query, max_results=TAVILY_MAX_RESULTS)
        print(f"[LIVE_LOOKUP] Tavily returned {len(search_results)} results")
    except Exception as e:
        logger.error(f"[LIVE_LOOKUP] Tavily search failed: {e}")
        return {
            "response": f"Web search failed: {str(e)}. Please check your TAVILY_API_KEY in .env.",
            "sources": [],
            "used_llm_for_answer": False,
            "search_backend": "tavily_web_search",
            "error": str(e),
        }

    if not search_results:
        return {
            "response": "No web search results found for this query. Try rephrasing.",
            "sources": [],
            "used_llm_for_answer": False,
            "search_backend": "tavily_web_search",
        }

    # 2. LLM summarization of search results (grounded in actual results)
    user_prompt = build_web_summary_user_prompt(query=query, search_results=search_results)
    llm = get_llm_client()

    print(f"[LIVE_LOOKUP] Summarizing {len(search_results)} results with LLM...")
    try:
        summary = llm.complete_generation(
            system_prompt=WEB_SUMMARY_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
    except Exception as e:
        logger.error(f"[LIVE_LOOKUP] LLM summarization failed: {e}")
        # Fallback: return raw search snippets
        summary = "Web search results (raw):\n" + "\n".join(
            f"- {r['title']}: {r['content'][:200]}" for r in search_results[:3]
        )

    sources = [
        {"title": r.get("title", ""), "url": r.get("url", "")}
        for r in search_results
    ]

    print(f"[LIVE_LOOKUP] Done. Returning summarized live search results via Tavily.")

    return {
        "response": summary,
        "sources": sources,
        "used_llm_for_answer": True,  # LLM used to summarize, not generate facts
        "search_backend": "tavily_web_search",
    }
