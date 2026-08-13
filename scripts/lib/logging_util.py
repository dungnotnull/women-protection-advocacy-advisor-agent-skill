"""Structured logging utilities for the skill engine.

Produces JSON-line logs to a rotating file handler and a human-readable
stream handler. All log records carry: timestamp, level, event, message,
and a structured ``fields`` payload. No third-party dependencies.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


class JsonLineFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        fields = getattr(record, "fields", None)
        if fields:
            payload["fields"] = fields
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def _coerce_level(level: str) -> int:
    mapping = {"DEBUG": logging.DEBUG, "INFO": logging.INFO,
               "WARNING": logging.WARNING, "ERROR": logging.ERROR}
    return mapping.get(str(level).upper(), logging.INFO)


def configure_logger(
    name: str = "wpa",
    level: str = "INFO",
    log_path: Optional[str] = None,
    structured: bool = True,
    rotate_bytes: int = 1_048_576,
    backup_count: int = 3,
) -> logging.Logger:
    """Build and return a configured logger.

    Parameters mirror ``config.yaml`` → ``logging``. The logger is reset on
    each call so repeated configuration in tests does not duplicate handlers.
    """
    logger = logging.getLogger(name)
    logger.setLevel(_coerce_level(level))
    for h in list(logger.handlers):
        logger.removeHandler(h)
        try:
            h.close()
        except Exception:
            pass

    stream = logging.StreamHandler(stream=sys.stdout)
    if structured:
        stream.setFormatter(JsonLineFormatter())
    else:
        stream.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logger.addHandler(stream)

    if log_path:
        try:
            p = Path(log_path)
            if not p.is_absolute():
                p = Path(os.getcwd()) / p
            p.parent.mkdir(parents=True, exist_ok=True)
            fh = logging.handlers.RotatingFileHandler(
                str(p), maxBytes=int(rotate_bytes), backupCount=int(backup_count), encoding="utf-8"
            )
            fh.setFormatter(JsonLineFormatter())
            logger.addHandler(fh)
        except Exception as exc:  # pragma: no cover - filesystem edge cases
            logger.warning("File logging unavailable: %s", exc, extra={"fields": {"log_path": log_path}})

    logger.propagate = False
    return logger


def log_event(logger: logging.Logger, event: str, level: str = "INFO", **fields: Any) -> None:
    """Emit a structured event log line with named fields."""
    getattr(logger, level.lower(), logger.info)(event, extra={"fields": fields})
