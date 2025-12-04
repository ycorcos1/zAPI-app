"""Centralized JSON logging configuration for zAPI."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """Format log records as JSON for CloudWatch compatibility."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if hasattr(record, "request_id") and record.request_id:
            log_obj["request_id"] = record.request_id
        if hasattr(record, "method") and record.method:
            log_obj["method"] = record.method
        if hasattr(record, "path") and record.path:
            log_obj["path"] = record.path
        if hasattr(record, "status_code") and record.status_code is not None:
            log_obj["status_code"] = record.status_code
        if hasattr(record, "latency_ms") and record.latency_ms is not None:
            log_obj["latency_ms"] = record.latency_ms
        if hasattr(record, "error_code") and record.error_code:
            log_obj["error_code"] = record.error_code

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_obj, ensure_ascii=False)


def get_logger(name: str = "zapi") -> logging.Logger:
    """Return a configured JSON logger instance."""
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger


