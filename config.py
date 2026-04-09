"""
config.py — Central configuration loader
Reads all settings from environment variables / .env file.
"""

import os
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv()


def _get(key: str, default=None, required: bool = False):
    value = os.getenv(key, default)
    if required and not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is not set. "
            f"Please copy .env.example to .env and fill in the values."
        )
    return value


# ─── Telegram ───────────────────────────────────────────────────────────────
TELEGRAM_TOKEN: str = _get("TELEGRAM_TOKEN", required=True)

# ─── LLM (LM Studio / OpenAI-compatible) ────────────────────────────────────
LLM_BASE_URL: str = _get("LLM_BASE_URL", "http://localhost:1234/v1")
LLM_MODEL: str = _get("LLM_MODEL", "local-model")
LLM_TEMPERATURE: float = float(_get("LLM_TEMPERATURE", "0.7"))
LLM_MAX_TOKENS: int = int(_get("LLM_MAX_TOKENS", "1024"))
LLM_TIMEOUT: int = int(_get("LLM_TIMEOUT", "60"))
LLM_RETRY_ATTEMPTS: int = int(_get("LLM_RETRY_ATTEMPTS", "3"))

# OpenAI fallback (optional)
OPENAI_API_KEY: str | None = _get("OPENAI_API_KEY")
OPENAI_MODEL: str = _get("OPENAI_MODEL", "gpt-4o-mini")

# ─── Web Search ──────────────────────────────────────────────────────────────
SEARCH_PROVIDER: str = _get("SEARCH_PROVIDER", "duckduckgo").lower()
TAVILY_API_KEY: str | None = _get("TAVILY_API_KEY")
SERPER_API_KEY: str | None = _get("SERPER_API_KEY")
SEARCH_MAX_RESULTS: int = int(_get("SEARCH_MAX_RESULTS", "5"))

# ─── Email ───────────────────────────────────────────────────────────────────
EMAIL_HOST: str = _get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT: int = int(_get("EMAIL_PORT", "587"))
EMAIL_USER: str = _get("EMAIL_USER", "")
EMAIL_PASSWORD: str = _get("EMAIL_PASSWORD", "")
EMAIL_TO: str = _get("EMAIL_TO", "")

# ─── Scheduler ───────────────────────────────────────────────────────────────
NEWS_JOB_HOUR: int = int(_get("NEWS_JOB_HOUR", "9"))
NEWS_JOB_MINUTE: int = int(_get("NEWS_JOB_MINUTE", "0"))
NEWS_QUERY: str = _get("NEWS_QUERY", "top world news today AI technology")

# ─── Document Output ─────────────────────────────────────────────────────────
DOC_OUTPUT_DIR: str = _get("DOC_OUTPUT_DIR", "agent_docs")

# ─── Logging ─────────────────────────────────────────────────────────────────
LOG_LEVEL: str = _get("LOG_LEVEL", "INFO").upper()
LOG_FILE: str = _get("LOG_FILE", "agent_bot.log")
LOG_MAX_BYTES: int = int(_get("LOG_MAX_BYTES", str(5 * 1024 * 1024)))  # 5 MB
LOG_BACKUP_COUNT: int = int(_get("LOG_BACKUP_COUNT", "3"))
