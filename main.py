"""
main.py — Entry Point
Starts the Telegram bot and APScheduler background job together.
Handles graceful shutdown on Ctrl+C / SIGTERM.
Network errors during startup are retried — bot never crashes on launch.
"""

import asyncio
import signal
import sys
import time

from telegram.error import NetworkError, TimedOut

from bot import create_bot_application, set_bot_commands
from scheduler import start_scheduler
from logger import setup_logger
import config

log = setup_logger("main")

STARTUP_RETRY_ATTEMPTS = 5   # How many times to retry if Telegram is unreachable at boot
STARTUP_RETRY_DELAY   = 5    # Seconds between startup retries


def _print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║          🤖  AI AGENT TELEGRAM BOT  🤖                  ║
║                                                          ║
║  LLM:      LM Studio (OpenAI-compatible)                 ║
║  Search:   DuckDuckGo / Tavily / Serper                  ║
║  Schedule: Daily news digest via email                   ║
╚══════════════════════════════════════════════════════════╝
""")


async def _try_register_commands(app, attempts: int = 3) -> None:
    """
    Register the bot command menu with Telegram.
    Non-fatal: if it fails after retries, the bot still runs fine —
    commands just won't appear in the menu button.
    """
    for attempt in range(1, attempts + 1):
        try:
            await set_bot_commands(app)
            return
        except (NetworkError, TimedOut) as e:
            log.warning(
                f"Could not register commands (attempt {attempt}/{attempts}): {e}"
            )
            if attempt < attempts:
                await asyncio.sleep(3)
        except Exception as e:
            log.warning(f"Command registration skipped: {e}")
            return

    log.warning(
        "Command menu registration failed — bot will still work normally. "
        "Commands will appear in the menu after reconnection."
    )


async def _start_polling_with_retry(app) -> bool:
    """
    Initialize the bot and start polling with retry on network errors.
    Returns True if started successfully.
    """
    for attempt in range(1, STARTUP_RETRY_ATTEMPTS + 1):
        try:
            log.info(
                f"Connecting to Telegram API "
                f"(attempt {attempt}/{STARTUP_RETRY_ATTEMPTS})..."
            )
            await app.initialize()
            await app.start()
            await app.updater.start_polling(
                allowed_updates=["message"],
                drop_pending_updates=True,
            )
            log.info("✅ Bot connected and polling started.")
            return True

        except (NetworkError, TimedOut) as e:
            log.warning(f"Startup network error: {e}")
            if attempt < STARTUP_RETRY_ATTEMPTS:
                log.info(f"Retrying in {STARTUP_RETRY_DELAY}s...")
                # Cleanup partial init before retrying
                try:
                    await app.shutdown()
                except Exception:
                    pass
                await asyncio.sleep(STARTUP_RETRY_DELAY)
            else:
                log.error(
                    "Cannot connect to Telegram after "
                    f"{STARTUP_RETRY_ATTEMPTS} attempts.\n"
                    "Possible causes:\n"
                    "  1. No internet connection\n"
                    "  2. Telegram API blocked — try a VPN\n"
                    "  3. Invalid TELEGRAM_TOKEN in .env\n"
                    "Check agent_bot.log for details."
                )
                return False

        except Exception as e:
            log.error(f"Fatal startup error: {e}")
            return False

    return False


async def main():
    """Main async entry point."""
    _print_banner()

    log.info("=" * 60)
    log.info("AI Agent Bot starting up...")
    log.info(f"  LLM URL:         {config.LLM_BASE_URL}")
    log.info(f"  LLM Model:       {config.LLM_MODEL}")
    log.info(f"  Search Provider: {config.SEARCH_PROVIDER.upper()}")
    log.info(f"  News Job:        {config.NEWS_JOB_HOUR:02d}:{config.NEWS_JOB_MINUTE:02d} daily")
    log.info(f"  Email To:        {config.EMAIL_TO or '(not configured)'}")
    log.info("=" * 60)

    # ── Start APScheduler (runs independently of Telegram) ──────────────────
    scheduler = start_scheduler()

    # ── Build Telegram bot application ───────────────────────────────────────
    app = create_bot_application()

    # ── Connect to Telegram with retry ───────────────────────────────────────
    started = await _start_polling_with_retry(app)
    if not started:
        if scheduler.running:
            scheduler.shutdown(wait=False)
        sys.exit(1)

    # ── Register command menu (non-fatal) ────────────────────────────────────
    await _try_register_commands(app)

    # ── Keep running ─────────────────────────────────────────────────────────
    log.info("Bot is running. Press Ctrl+C to stop.")
    print("\n  ✅ Bot is ONLINE — open Telegram and send a message!\n")

    stop_event = asyncio.Event()

    def _signal_handler():
        log.info("Shutdown signal received.")
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _signal_handler)
        except (NotImplementedError, RuntimeError):
            pass  # Windows limitation — KeyboardInterrupt handles it

    try:
        await stop_event.wait()
    except (KeyboardInterrupt, SystemExit):
        pass

    # ── Graceful shutdown ─────────────────────────────────────────────────────
    log.info("Shutting down...")
    try:
        if app.updater.running:
            await app.updater.stop()
        await app.stop()
        await app.shutdown()
    except Exception as e:
        log.warning(f"Error during bot shutdown: {e}")

    if scheduler.running:
        scheduler.shutdown(wait=False)
        log.info("Scheduler stopped.")

    log.info("✅ AI Agent Bot shut down cleanly.")


if __name__ == "__main__":
    # Windows requires ProactorEventLoop for subprocess/network support
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user.")
