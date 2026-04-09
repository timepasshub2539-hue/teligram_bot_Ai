"""
bot.py — Telegram Bot Handlers
Handles all Telegram interactions using python-telegram-bot v20+ (async).
"""

import asyncio
from pathlib import Path

from telegram import Update, BotCommand
from telegram.error import NetworkError, TimedOut, RetryAfter, BadRequest
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.constants import ParseMode, ChatAction

import config
from agent import agent
from scheduler import run_daily_news_job
from logger import setup_logger

log = setup_logger("bot")

MAX_RETRIES = 3


# ─── Core Helpers ─────────────────────────────────────────────────────────────

async def _typing_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a typing indicator — silently ignore all network errors."""
    try:
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING,
        )
    except Exception:
        pass  # Non-critical; never let this crash the handler


async def _send_reply(
    update: Update,
    text: str,
    parse_mode: str = ParseMode.MARKDOWN,
) -> bool:
    """
    Send a text reply with automatic retry on transient network errors.
    On Markdown parse errors, immediately retries as plain text (no Markdown).
    Returns True on success.
    """
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            await update.message.reply_text(text, parse_mode=parse_mode)
            return True

        except RetryAfter as e:
            # Telegram rate-limiting: wait exactly as long as told
            log.warning(f"Rate limited by Telegram — waiting {e.retry_after}s")
            await asyncio.sleep(e.retry_after)

        except BadRequest as e:
            # Telegram rejected the message content (e.g. broken Markdown)
            err_str = str(e).lower()
            if parse_mode and ("parse" in err_str or "entity" in err_str or "can't" in err_str):
                log.warning(f"Markdown parse error from Telegram — sending as plain text: {e}")
                # Retry immediately as plain text — do NOT loop further
                return await _send_reply(update, text, parse_mode=None)
            log.error(f"Telegram BadRequest (not parse-related): {e}")
            return False

        except (NetworkError, TimedOut) as e:
            # Transient connection issue — retry with backoff
            log.warning(f"Network error on send (attempt {attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(2 ** attempt)  # 2s, 4s
            else:
                log.error("All retry attempts exhausted — message not delivered.")
                return False

        except Exception as e:
            log.error(f"Unexpected send error: {e}")
            return False

    return False


async def _send_document_file(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    filepath: str,
) -> None:
    """Send a file as a Telegram document with retry on network errors."""
    file_path = Path(filepath)

    if not file_path.exists():
        await _send_reply(update, "⚠️ Document file not found on disk. Please try again.")
        return

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id,
                action=ChatAction.UPLOAD_DOCUMENT,
            )
            with open(filepath, "rb") as f:
                await update.message.reply_document(
                    document=f,
                    filename=file_path.name,
                    caption=f"📄 {file_path.stem.replace('_', ' ').title()}",
                )
            log.info(f"Document sent: {file_path.name} → chat {update.effective_chat.id}")
            return

        except RetryAfter as e:
            log.warning(f"Rate limited sending document — waiting {e.retry_after}s")
            await asyncio.sleep(e.retry_after)

        except (NetworkError, TimedOut) as e:
            log.warning(f"Network error sending document (attempt {attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(2 ** attempt)
            else:
                log.error("Failed to send document after all retries.")
                await _send_reply(
                    update,
                    f"⚠️ Network error while uploading document.\n"
                    f"The file was saved locally as: `{file_path.name}`",
                )

        except Exception as e:
            log.error(f"Unexpected error sending document: {e}")
            return


# ─── Command Handlers ─────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user = update.effective_user
    log.info(f"/start from {user.username or user.id}")

    welcome = (
        f"👋 Hello *{user.first_name}*! I'm your AI Agent powered by LM Studio.\n\n"
        "Here's what I can do:\n\n"
        "🔍 *Web Search* — Ask about news, prices, or trends\n"
        "📄 *Documents* — Generate reports or PDFs\n"
        "🤖 *Direct Answers* — Ask me anything\n\n"
        "*Examples:*\n"
        "• `What's the latest news on AI?`\n"
        "• `Give me a report on quantum computing`\n"
        "• `Compare Python vs JavaScript`\n\n"
        "Type /help for all commands."
    )
    await _send_reply(update, welcome)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    help_text = (
        "*AI Agent Bot — Help*\n\n"
        "*Commands:*\n"
        "`/start` — Welcome message\n"
        "`/help` — This help message\n"
        "`/status` — Check bot and LLM status\n"
        "`/news` — Manually trigger news digest email\n"
        "`/provider` — Show current search provider\n\n"
        "*Smart Routing:*\n"
        "• `latest / news / price / today / trend` → Web Search\n"
        "• `report / document / pdf / summary` → Generate Document\n"
        "• Everything else → Direct LLM Answer\n\n"
        f"*Active Search Provider:* `{config.SEARCH_PROVIDER.upper()}`"
    )
    await _send_reply(update, help_text)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /status — check LLM and config status."""
    await _typing_action(update, context)

    try:
        import requests
        r = requests.get(
            f"{config.LLM_BASE_URL.rstrip('/')}/models", timeout=5
        )
        if r.status_code == 200:
            models = r.json().get("data", [])
            model_list = "\n".join(f"  • `{m.get('id', '?')}`" for m in models[:5])
            llm_status = f"✅ LM Studio Online\n{model_list or '  • (no models listed)'}"
        else:
            llm_status = f"⚠️ LM Studio status {r.status_code}"
    except Exception:
        if config.OPENAI_API_KEY:
            llm_status = "❌ LM Studio offline | ✅ OpenAI fallback active"
        else:
            llm_status = "❌ LM Studio offline | No fallback configured"

    email_ok = all([config.EMAIL_USER, config.EMAIL_PASSWORD, config.EMAIL_TO])

    status_msg = (
        "*AI Agent Status*\n\n"
        f"*LLM:* {llm_status}\n\n"
        f"*Search:* `{config.SEARCH_PROVIDER.upper()}`\n"
        f"*Email:* {'✅ Configured' if email_ok else '⚠️ Not configured'}\n"
        f"*Daily News:* `{config.NEWS_JOB_HOUR:02d}:{config.NEWS_JOB_MINUTE:02d}` daily\n"
        f"*Model:* `{config.LLM_MODEL}`\n"
        f"*LLM URL:* `{config.LLM_BASE_URL}`"
    )
    await _send_reply(update, status_msg)


async def cmd_news(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /news — manually trigger the daily news job."""
    log.info(f"/news triggered by {update.effective_user.id}")
    await _send_reply(
        update,
        "Fetching today's top news and sending email digest...\nThis may take a moment.",
        parse_mode=None,
    )
    await _typing_action(update, context)

    loop = asyncio.get_event_loop()
    success = await loop.run_in_executor(None, run_daily_news_job)

    if success:
        await _send_reply(update, f"✅ News digest sent to `{config.EMAIL_TO}`!")
    else:
        await _send_reply(
            update,
            "❌ Failed to send news digest. Check logs and email config.",
            parse_mode=None,
        )


async def cmd_provider(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /provider — show search provider status."""
    current = config.SEARCH_PROVIDER
    provider_info = {
        "duckduckgo": "🦆 DuckDuckGo (free, no key needed)",
        "tavily": f"🔭 Tavily ({'✅ key set' if config.TAVILY_API_KEY else '❌ no key'})",
        "serper": f"🔍 Serper ({'✅ key set' if config.SERPER_API_KEY else '❌ no key'})",
    }
    lines = "\n".join(
        f"{'→' if k == current else '  '} {v}"
        for k, v in provider_info.items()
    )
    msg = (
        "*Search Provider Status*\n\n"
        f"{lines}\n\n"
        f"*Active:* `{current.upper()}`\n"
        "Change via `SEARCH_PROVIDER` in `.env` and restart."
    )
    await _send_reply(update, msg)


# ─── Main Message Handler ─────────────────────────────────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route all text messages through the AI agent."""
    user_message = update.message.text
    chat_id = update.effective_chat.id
    user = update.effective_user

    log.info(f"Message from {user.username or user.id} [chat={chat_id}]: {user_message!r}")

    await _typing_action(update, context)

    # Run the agent in a thread pool (keeps async event loop free)
    loop = asyncio.get_event_loop()
    try:
        response = await loop.run_in_executor(None, agent, user_message, chat_id)
    except Exception as e:
        log.exception(f"Agent executor error: {e}")
        await _send_reply(
            update,
            "❌ The agent encountered an error. Please try again.",
            parse_mode=None,
        )
        return

    if response.response_type == "document" and response.filepath:
        # Notify user, then send the file
        await _send_reply(update, response.text)
        await _send_document_file(update, context, response.filepath)

    else:
        text = response.text
        if len(text) > 4000:
            # Split into chunks (Telegram max 4096 chars)
            for chunk in [text[i:i+4000] for i in range(0, len(text), 4000)]:
                await _send_reply(update, chunk)
        else:
            await _send_reply(update, text)


# ─── Error Handler ────────────────────────────────────────────────────────────

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Global error handler — silently absorbs transient network errors
    so they don't spam logs. Real errors are logged fully.
    """
    error = context.error

    # Transient network errors — just log a one-liner, don't notify user
    if isinstance(error, (NetworkError, TimedOut)):
        log.warning(f"Transient network error (suppressed): {error}")
        return

    if isinstance(error, RetryAfter):
        log.warning(f"Telegram rate limit — retry after {error.retry_after}s")
        return

    # Genuine errors — log with full traceback
    log.error("Unhandled bot error:", exc_info=error)

    # Try to notify user, but NEVER raise if this also fails
    if isinstance(update, Update) and update.message:
        try:
            await update.message.reply_text(
                "⚠️ An unexpected error occurred. Please try again."
            )
        except Exception:
            pass  # Swallow — never raise inside error_handler


# ─── App Builder ──────────────────────────────────────────────────────────────

def create_bot_application() -> Application:
    """Build and return the fully configured Telegram Application."""
    app = ApplicationBuilder().token(config.TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("news", cmd_news))
    app.add_handler(CommandHandler("provider", cmd_provider))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    log.info("Bot application configured.")
    return app


async def set_bot_commands(app: Application) -> None:
    """
    Register the command menu visible in Telegram.
    Raises NetworkError/TimedOut so the caller (_try_register_commands in main.py)
    can retry — but never crashes the bot if it ultimately fails.
    """
    commands = [
        BotCommand("start", "Welcome message"),
        BotCommand("help", "Usage guide"),
        BotCommand("status", "Check bot and LLM status"),
        BotCommand("news", "Send daily news digest now"),
        BotCommand("provider", "Show active search provider"),
    ]
    await app.bot.set_my_commands(commands)
    log.info("Bot commands registered.")

