"""
web_search.py — Tavily search wrapper. Clearly distinct from RAG/vector path.
"""
from abc import ABC, abstractmethod
from typing import Optional
from app.config import TAVILY_API_KEY, TAVILY_MAX_RESULTS


class WebSearchClient(ABC):
    """Abstract interface for web search — swap Tavily for another provider if needed."""

    @abstractmethod
    def search(self, query: str, max_results: Optional[int] = None) -> list[dict]:
        """
        Run a web search and return list of results.
        Each result: {title, url, content, score}
        """
        ...


class TavilySearchClient(WebSearchClient):
    """Concrete Tavily implementation."""

    def __init__(self, api_key: Optional[str] = None):
        from tavily import TavilyClient
        self._client = TavilyClient(api_key=api_key or TAVILY_API_KEY)

    def search(self, query: str, max_results: Optional[int] = None) -> list[dict]:
        k = max_results or TAVILY_MAX_RESULTS
        print(f"[WEB_SEARCH] Calling Tavily API for: '{query}' (max_results={k})")
        response = self._client.search(
            query=query,
            max_results=k,
            search_depth="advanced",
            include_raw_content=False,
        )
        results = []
        for r in response.get("results", []):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", ""),
                "score": r.get("score", 0.0),
            })
        return results


class MockWebSearchClient(WebSearchClient):
    """Mock for testing — returns canned results without hitting the API."""

    def search(self, query: str, max_results: Optional[int] = None) -> list[dict]:
        return [
            {
                "title": f"Mock result for: {query}",
                "url": "https://example.com/mock",
                "content": f"This is mock search content about: {query}. Salary ranges vary by location and experience.",
                "score": 0.9,
            }
        ]


# Module-level singleton
_web_search_client: Optional[WebSearchClient] = None


def get_web_search_client() -> WebSearchClient:
    global _web_search_client
    if _web_search_client is None:
        _web_search_client = TavilySearchClient()
    return _web_search_client


def set_web_search_client(client: WebSearchClient) -> None:
    """Allow injection of a mock client for testing."""
    global _web_search_client
    _web_search_client = client
