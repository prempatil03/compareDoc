"""Error log that records status only, never file contents."""

from __future__ import annotations

import logging
from pathlib import Path

_LOG_PATH = Path.home() / ".comparedoc" / "error.log"


def get_logger() -> logging.Logger:
    logger = logging.getLogger("comparedoc")
    if logger.handlers:
        return logger
    _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(_LOG_PATH, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def log_error(message: str) -> None:
    get_logger().error(message)
