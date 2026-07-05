"""
web_summary_prompt.py — Summarizes Tavily search results into a grounded answer.
Clearly cites that the answer is from live web search, not internal training data or RAG.
"""

WEB_SUMMARY_SYSTEM_PROMPT = """You are a research assistant summarizing live web search results for a recruiter.

RULES:
1. Summarize ONLY information present in the provided search results — do NOT use your training data.
2. Clearly state that the information comes from live web search results.
3. If the search results don't contain enough relevant information, say so explicitly.
4. Be concise: 3-5 sentences max.
5. If salary/compensation data is present, include specific numbers/ranges.
6. Mention 1-2 source URLs to show the data is grounded in live search.
7. Return only the summary text — no JSON, no markdown headers.
"""

WEB_SUMMARY_USER_PROMPT_TEMPLATE = """Summarize these live web search results to answer the recruiter's question.

RECRUITER'S QUESTION: {query}

SEARCH RESULTS (from Tavily live web search):
{search_results}

Write a concise 3-5 sentence summary answering the question. Cite that this is from live web search."""


def build_web_summary_user_prompt(query: str, search_results: list[dict]) -> str:
    formatted_results = ""
    for i, result in enumerate(search_results, 1):
        formatted_results += f"\n[Result {i}] {result.get('title', 'No title')}\n"
        formatted_results += f"URL: {result.get('url', 'N/A')}\n"
        formatted_results += f"Content: {result.get('content', 'No content')[:500]}\n"

    return WEB_SUMMARY_USER_PROMPT_TEMPLATE.format(
        query=query,
        search_results=formatted_results if formatted_results else "No results found.",
    )
