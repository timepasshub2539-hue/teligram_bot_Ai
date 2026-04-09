"""
search.py — Web Search Abstraction Layer
Supports DuckDuckGo (free), Tavily, and Serper providers.
Switch via SEARCH_PROVIDER env var.
"""

from typing import Literal
import requests

import config
from logger import setup_logger

log = setup_logger("search")

SearchResult = dict  # {title: str, snippet: str, link: str}
Provider = Literal["duckduckgo", "tavily", "serper"]


# ─── DuckDuckGo ──────────────────────────────────────────────────────────────

def _search_duckduckgo(query: str, max_results: int) -> list[SearchResult]:
    """
    Search using DuckDuckGo — no API key required.
    Uses the duckduckgo-search library.
    """
    try:
        from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "snippet": r.get("body", ""),
                    "link": r.get("href", ""),
                })
        log.info(f"DuckDuckGo returned {len(results)} results for: {query!r}")
        return results

    except ImportError:
        raise ImportError(
            "duckduckgo-search not installed. Run: pip install duckduckgo-search"
        )
    except Exception as e:
        log.error(f"DuckDuckGo search error: {e}")
        return []


# ─── Tavily ──────────────────────────────────────────────────────────────────

def _search_tavily(query: str, max_results: int) -> list[SearchResult]:
    """
    Search using Tavily API — optimized for AI agents.
    Requires TAVILY_API_KEY.
    """
    if not config.TAVILY_API_KEY:
        raise ValueError("TAVILY_API_KEY is not set. Set it in your .env file.")

    url = "https://api.tavily.com/search"
    payload = {
        "api_key": config.TAVILY_API_KEY,
        "query": query,
        "max_results": max_results,
        "search_depth": "basic",
        "include_answer": False,
        "include_raw_content": False,
    }

    try:
        response = requests.post(url, json=payload, timeout=15)
        response.raise_for_status()
        data = response.json()

        results = [
            {
                "title": r.get("title", ""),
                "snippet": r.get("content", ""),
                "link": r.get("url", ""),
            }
            for r in data.get("results", [])
        ]
        log.info(f"Tavily returned {len(results)} results for: {query!r}")
        return results

    except Exception as e:
        log.error(f"Tavily search error: {e}")
        return []


# ─── Serper ──────────────────────────────────────────────────────────────────

def _search_serper(query: str, max_results: int) -> list[SearchResult]:
    """
    Search using Serper API — Google search proxy.
    Requires SERPER_API_KEY.
    """
    if not config.SERPER_API_KEY:
        raise ValueError("SERPER_API_KEY is not set. Set it in your .env file.")

    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": config.SERPER_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "q": query,
        "num": max_results,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        response.raise_for_status()
        data = response.json()

        results = [
            {
                "title": r.get("title", ""),
                "snippet": r.get("snippet", ""),
                "link": r.get("link", ""),
            }
            for r in data.get("organic", [])[:max_results]
        ]
        log.info(f"Serper returned {len(results)} results for: {query!r}")
        return results

    except Exception as e:
        log.error(f"Serper search error: {e}")
        return []


# ─── Public Interface ────────────────────────────────────────────────────────

def search_web(
    query: str,
    provider: Provider = None,
    max_results: int = None,
) -> list[SearchResult]:
    """
    Perform a web search using the configured or specified provider.

    Args:
        query:       The search query string.
        provider:    Override the default SEARCH_PROVIDER. One of:
                     'duckduckgo', 'tavily', 'serper'
        max_results: Maximum number of results to return.

    Returns:
        List of dicts with keys: title, snippet, link
    """
    provider = (provider or config.SEARCH_PROVIDER).lower()
    max_results = max_results or config.SEARCH_MAX_RESULTS

    log.info(f"Searching [{provider.upper()}]: {query!r}")

    providers = {
        "duckduckgo": _search_duckduckgo,
        "tavily": _search_tavily,
        "serper": _search_serper,
    }

    if provider not in providers:
        log.warning(
            f"Unknown provider '{provider}'. Falling back to duckduckgo."
        )
        provider = "duckduckgo"

    try:
        results = providers[provider](query, max_results)
    except ValueError as e:
        # Missing API key — fall back to DuckDuckGo
        log.warning(f"{e} Falling back to DuckDuckGo.")
        results = _search_duckduckgo(query, max_results)

    return results


def format_results_as_text(results: list[SearchResult]) -> str:
    """Format search results as readable text for display."""
    if not results:
        return "No search results found."

    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"{i}. **{r['title']}**")
        if r.get("snippet"):
            lines.append(f"   {r['snippet']}")
        if r.get("link"):
            lines.append(f"   🔗 {r['link']}")
        lines.append("")

    return "\n".join(lines).strip()
