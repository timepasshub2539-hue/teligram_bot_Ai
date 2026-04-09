"""
agent.py — Core AI Agent Decision Engine
Handles intent detection, routing, and response generation.
"""

import re
from dataclasses import dataclass
from typing import Literal

import config
from llm import ask_llm, format_search_results_prompt, SYSTEM_PROMPT
from search import search_web
from document_gen import generate_document
from logger import setup_logger

log = setup_logger("agent")


# ─── Intent Keywords ─────────────────────────────────────────────────────────

SEARCH_KEYWORDS = [
    "latest", "news", "price", "today", "trend", "compare",
    "current", "recent", "now", "update", "stock", "weather",
    "score", "result", "announcement", "release", "new",
]

DOCUMENT_KEYWORDS = [
    "report", "document", "pdf", "summary", "write",
    "create a", "generate", "file", "essay", "article",
    "analysis", "overview", "breakdown", "whitepaper",
]


# ─── Response Types ──────────────────────────────────────────────────────────

@dataclass
class AgentResponse:
    """Structured response from the agent."""
    response_type: Literal["text", "document"]
    text: str                      # Always present — text reply or doc description
    filepath: str | None = None    # Set when response_type == "document"
    search_results: list | None = None


# ─── Intent Detection ─────────────────────────────────────────────────────────

def _detect_intent(message: str) -> Literal["search", "document", "direct"]:
    """
    Classify user intent based on keyword matching.

    Returns:
        'search'   — query needs real-time web data
        'document' — query requests a file/report/PDF
        'direct'   — standard LLM answer
    """
    lowered = message.lower()

    # Document intent has priority
    for kw in DOCUMENT_KEYWORDS:
        if kw in lowered:
            log.debug(f"Intent: DOCUMENT (matched: '{kw}')")
            return "document"

    # Search intent
    for kw in SEARCH_KEYWORDS:
        # Match whole word to avoid false positives (e.g., "trendy")
        if re.search(rf"\b{re.escape(kw)}\b", lowered):
            log.debug(f"Intent: SEARCH (matched: '{kw}')")
            return "search"

    log.debug("Intent: DIRECT (no keywords matched)")
    return "direct"


# ─── Handlers ────────────────────────────────────────────────────────────────

def _handle_search(query: str) -> AgentResponse:
    """Perform web search and synthesize LLM answer."""
    log.info(f"Performing web search: {query!r}")
    results = search_web(query)

    if not results:
        log.warning("No search results found; falling back to direct answer.")
        text = ask_llm(
            f"{query}\n\n(Note: Web search returned no results. "
            f"Answer from your knowledge.)"
        )
        return AgentResponse(response_type="text", text=text)

    prompt = format_search_results_prompt(query, results)
    text = ask_llm(prompt)

    return AgentResponse(
        response_type="text",
        text=text,
        search_results=results,
    )


def _handle_document(query: str) -> AgentResponse:
    """Generate a document based on the user's query."""
    log.info(f"Generating document for: {query!r}")

    # Determine document type from query
    doc_type = "pdf"
    if any(kw in query.lower() for kw in ["txt", "text file", "plain text"]):
        doc_type = "txt"

    # Extract a clean title from the query
    title = re.sub(
        r"\b(give me|create|generate|write|make|a|an|the|report on|document on|"
        r"pdf on|summary of|about)\b",
        "",
        query,
        flags=re.IGNORECASE,
    ).strip().title() or "AI Agent Report"

    # Get LLM to write the document content
    content_prompt = (
        f"Write a comprehensive, well-structured report on: {query}\n\n"
        f"Use the following format:\n"
        f"# Executive Summary\n"
        f"## Key Points\n"
        f"## Detailed Analysis\n"
        f"## Conclusion\n\n"
        f"Be thorough and informative. Use bullet points where appropriate."
    )
    content = ask_llm(content_prompt, max_tokens=2048)

    filepath = generate_document(title, content, doc_type=doc_type)

    return AgentResponse(
        response_type="document",
        text=f"📄 I've generated a {doc_type.upper()} report on *{title}*.",
        filepath=filepath,
    )


def _handle_direct(query: str) -> AgentResponse:
    """Answer directly using the LLM."""
    log.info(f"Direct LLM answer for: {query!r}")
    text = ask_llm(query)
    return AgentResponse(response_type="text", text=text)


# ─── Main Agent Entry Point ───────────────────────────────────────────────────

def agent(user_message: str, chat_id: int = None) -> AgentResponse:
    """
    Core agent function. Detects intent and routes to the appropriate handler.

    Args:
        user_message: The user's raw input text.
        chat_id:      Telegram chat ID (for logging context).

    Returns:
        AgentResponse with text and optional document filepath.
    """
    log.info(f"[chat={chat_id}] Agent processing: {user_message!r}")

    if not user_message or not user_message.strip():
        return AgentResponse(
            response_type="text",
            text="Please send me a message and I'll be happy to help! 😊",
        )

    try:
        intent = _detect_intent(user_message)

        if intent == "search":
            return _handle_search(user_message)
        elif intent == "document":
            return _handle_document(user_message)
        else:
            return _handle_direct(user_message)

    except RuntimeError as e:
        # LLM unavailable
        log.error(f"LLM error: {e}")
        return AgentResponse(
            response_type="text",
            text=(
                "⚠️ I'm having trouble connecting to the AI model right now.\n\n"
                "Please make sure LM Studio is running and the server is started "
                "(http://localhost:1234).\n\n"
                "If you're using OpenAI fallback, check your OPENAI_API_KEY."
            ),
        )
    except Exception as e:
        log.exception(f"Unexpected agent error: {e}")
        return AgentResponse(
            response_type="text",
            text=(
                "❌ An unexpected error occurred. Please try again.\n"
                f"Error: {str(e)[:100]}"
            ),
        )
