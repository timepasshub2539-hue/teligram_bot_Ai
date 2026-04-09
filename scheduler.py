"""
scheduler.py — APScheduler Daily News Job
Fetches top news, summarizes with LLM, and sends via email.
"""

from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from search import search_web
from llm import ask_llm
from email_sender import send_email
from logger import setup_logger

log = setup_logger("scheduler")


def run_daily_news_job() -> bool:
    """
    Scheduled daily task:
    1. Fetch top news via web search
    2. Summarize with LLM
    3. Send summary email

    Returns:
        True on success, False on failure.
    """
    log.info("🗞️ Starting daily news job...")

    try:
        # ── Step 1: Fetch news ────────────────────────────────────────────────
        log.info(f"Searching for news: {config.NEWS_QUERY!r}")
        results = search_web(config.NEWS_QUERY, max_results=8)

        if not results:
            log.warning("No news results found. Skipping email.")
            return False

        # Format results for the LLM
        news_text = "\n\n".join(
            f"Title: {r['title']}\nSummary: {r['snippet']}\nURL: {r['link']}"
            for r in results
        )

        # ── Step 2: LLM Summary ───────────────────────────────────────────────
        log.info("Generating LLM news summary...")
        today = datetime.now().strftime("%B %d, %Y")

        summary_prompt = (
            f"Today is {today}. Here are today's top news stories:\n\n"
            f"{news_text}\n\n"
            f"Please create a concise daily news digest:\n"
            f"1. Write a brief intro paragraph (2-3 sentences)\n"
            f"2. List each story as a bullet point with: headline, 1-2 sentence summary, "
            f"and relevance\n"
            f"3. End with a brief 'Key Takeaway' section\n\n"
            f"Format for email. Be professional but engaging."
        )

        summary = ask_llm(summary_prompt, max_tokens=1500)
        log.debug(f"LLM summary generated ({len(summary)} chars)")

        # ── Step 3: Build email body ──────────────────────────────────────────
        email_body = (
            f"📅 Daily News Digest — {today}\n\n"
            f"{summary}\n\n"
            f"─────────────────────────────────\n"
            f"📰 Source Links:\n"
        )
        for i, r in enumerate(results, 1):
            email_body += f"  {i}. {r['title'][:60]}...\n     {r['link']}\n"

        # ── Step 4: Send Email ────────────────────────────────────────────────
        subject = f"🗞️ Top News Today — {today}"
        success = send_email(subject=subject, body=email_body)

        if success:
            log.info("✅ Daily news job completed successfully.")
        else:
            log.error("❌ Daily news job: email failed to send.")

        return success

    except Exception as e:
        log.exception(f"Daily news job error: {e}")
        return False


def create_scheduler() -> BackgroundScheduler:
    """
    Create and configure the APScheduler background scheduler.

    Returns:
        Configured BackgroundScheduler (not yet started).
    """
    scheduler = BackgroundScheduler(
        job_defaults={
            "coalesce": True,        # Prevent duplicate runs if job was missed
            "max_instances": 1,      # Only one instance at a time
            "misfire_grace_time": 3600,  # Run even if up to 1h late
        }
    )

    # Daily news job
    scheduler.add_job(
        func=run_daily_news_job,
        trigger=CronTrigger(
            hour=config.NEWS_JOB_HOUR,
            minute=config.NEWS_JOB_MINUTE,
        ),
        id="daily_news",
        name="Daily News Digest",
        replace_existing=True,
    )

    log.info(
        f"Scheduler configured: daily news at "
        f"{config.NEWS_JOB_HOUR:02d}:{config.NEWS_JOB_MINUTE:02d}"
    )
    return scheduler


def start_scheduler() -> BackgroundScheduler:
    """Start the scheduler and return it."""
    scheduler = create_scheduler()
    scheduler.start()
    log.info("✅ Background scheduler started.")

    # Show next run times
    for job in scheduler.get_jobs():
        log.info(f"  Job: {job.name} | Next run: {job.next_run_time}")

    return scheduler
