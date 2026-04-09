"""
logger.py — Centralized logging configuration
Provides rotating file handler + colored console output.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler

import config


def setup_logger(name: str = "agent_bot") -> logging.Logger:
    """
    Set up and return a logger with rotating file handler and console handler.
    Call once at startup; subsequent calls with the same name return the cached logger.
    """
    logger = logging.getLogger(name)

    # Avoid duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, config.LOG_LEVEL, logging.INFO))

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Console handler ──────────────────────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)
    console_handler.setLevel(getattr(logging, config.LOG_LEVEL, logging.INFO))

    # ── Rotating file handler ────────────────────────────────────────────────
    file_handler = RotatingFileHandler(
        filename=config.LOG_FILE,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    file_handler.setLevel(logging.DEBUG)  # Capture everything in file

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


# Module-level default logger
log = setup_logger()
