"""
llm.py — LLM Integration Module
Supports LM Studio (OpenAI-compatible) with optional OpenAI API fallback.
Includes retry logic with exponential backoff.
"""

import time
import json
from typing import Optional

import requests

import config
from logger import setup_logger

log = setup_logger("llm")

SYSTEM_PROMPT = """You are an intelligent AI agent assistant.

Your capabilities:
- Decide when to use tools (web search, document generation)
- Synthesize web search results into clear, accurate answers
- Generate well-structured documents and reports when requested
- Keep answers concise, useful, and formatted cleanly
- For product comparisons use: 📱 Name | 💰 Price | ⭐ Rating | 🧠 Reason format
- For news summaries use bullet points

Always be helpful, accurate, and professional."""


def _call_openai_compatible(
    messages: list[dict],
    base_url: str,
    model: str,
    api_key: str = "not-needed",
    temperature: float = None,
    max_tokens: int = None,
    timeout: int = None,
) -> str:
    """Make a single call to an OpenAI-compatible endpoint."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature or config.LLM_TEMPERATURE,
        "max_tokens": max_tokens or config.LLM_MAX_TOKENS,
        "stream": False,
    }

    url = f"{base_url.rstrip('/')}/chat/completions"
    log.debug(f"POST {url} | model={model} | messages={len(messages)}")

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=timeout or config.LLM_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()

    content = data["choices"][0]["message"]["content"]
    log.debug(f"LLM response ({len(content)} chars): {content[:100]}...")
    return content.strip()


def ask_llm(
    user_message: str,
    system_prompt: str = SYSTEM_PROMPT,
    conversation_history: Optional[list[dict]] = None,
    temperature: float = None,
    max_tokens: int = None,
) -> str:
    """
    Send a message to the LLM and return the response text.

    Args:
        user_message:          The user's query or prompt.
        system_prompt:         Override the default system prompt.
        conversation_history:  Optional prior messages for multi-turn context.
        temperature:           Override default temperature.
        max_tokens:            Override default max_tokens.

    Returns:
        Assistant response as a string.

    Raises:
        RuntimeError: If all retry attempts fail.
    """
    messages = [{"role": "system", "content": system_prompt}]

    if conversation_history:
        messages.extend(conversation_history)

    messages.append({"role": "user", "content": user_message})

    # ── Try LM Studio first ──────────────────────────────────────────────────
    last_error: Exception | None = None
    for attempt in range(1, config.LLM_RETRY_ATTEMPTS + 1):
        try:
            log.info(f"LLM call attempt {attempt}/{config.LLM_RETRY_ATTEMPTS} [LM Studio]")
            return _call_openai_compatible(
                messages=messages,
                base_url=config.LLM_BASE_URL,
                model=config.LLM_MODEL,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except requests.exceptions.ConnectionError as e:
            last_error = e
            log.warning(f"LM Studio connection failed (attempt {attempt}): {e}")
            # Don't retry connection errors immediately if OpenAI fallback exists
            if config.OPENAI_API_KEY:
                break
            backoff = 2 ** attempt
            log.info(f"Retrying in {backoff}s...")
            time.sleep(backoff)
        except requests.exceptions.Timeout as e:
            last_error = e
            log.warning(f"LM Studio timeout (attempt {attempt}): {e}")
            backoff = 2 ** attempt
            time.sleep(backoff)
        except Exception as e:
            last_error = e
            log.error(f"LM Studio error (attempt {attempt}): {e}")
            backoff = 2 ** attempt
            if attempt < config.LLM_RETRY_ATTEMPTS:
                time.sleep(backoff)

    # ── OpenAI Fallback ──────────────────────────────────────────────────────
    if config.OPENAI_API_KEY:
        log.info("Falling back to OpenAI API...")
        for attempt in range(1, config.LLM_RETRY_ATTEMPTS + 1):
            try:
                return _call_openai_compatible(
                    messages=messages,
                    base_url="https://api.openai.com/v1",
                    model=config.OPENAI_MODEL,
                    api_key=config.OPENAI_API_KEY,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                last_error = e
                log.error(f"OpenAI fallback error (attempt {attempt}): {e}")
                if attempt < config.LLM_RETRY_ATTEMPTS:
                    time.sleep(2 ** attempt)

    raise RuntimeError(
        f"LLM unavailable after {config.LLM_RETRY_ATTEMPTS} attempts. "
        f"Last error: {last_error}"
    )


def summarize_content(content: str, max_words: int = 300) -> str:
    """Summarize a block of text using the LLM."""
    prompt = (
        f"Summarize the following content in {max_words} words or less. "
        f"Use bullet points where appropriate:\n\n{content}"
    )
    return ask_llm(prompt)


def format_search_results_prompt(query: str, results: list[dict]) -> str:
    """
    Build an LLM prompt that includes search results as context.
    """
    results_text = "\n\n".join(
        f"[{i+1}] **{r.get('title', 'No Title')}**\n"
        f"{r.get('snippet', '')}\n"
        f"Source: {r.get('link', '')}"
        for i, r in enumerate(results)
    )

    return (
        f"Using the following web search results for the query: '{query}'\n\n"
        f"{results_text}\n\n"
        f"Please provide a comprehensive, accurate, and well-structured answer. "
        f"Cite sources where relevant."
    )
