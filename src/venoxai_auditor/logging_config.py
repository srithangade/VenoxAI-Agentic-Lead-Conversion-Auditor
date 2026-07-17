"""Structured logging helpers with basic PII and secret redaction."""

from __future__ import annotations

import logging
import re

EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?1[ .-]?)?(?:\(?\d{3}\)?[ .-]?)\d{3}[ .-]?\d{4}(?!\d)")
API_KEY_PATTERN = re.compile(r"\bsk-ant-[A-Za-z0-9_-]+\b")


def redact_sensitive_text(value: str) -> str:
    """Redact obvious contact details and Anthropic-style keys from log text."""

    value = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", value)
    value = PHONE_PATTERN.sub("[REDACTED_PHONE]", value)
    return API_KEY_PATTERN.sub("[REDACTED_API_KEY]", value)


class RedactionFilter(logging.Filter):
    """Sanitize a log record before handlers render it."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_sensitive_text(str(record.msg))
        if isinstance(record.args, dict):
            record.args = {
                key: redact_sensitive_text(str(value)) for key, value in record.args.items()
            }
        elif record.args:
            record.args = tuple(redact_sensitive_text(str(arg)) for arg in record.args)
        return True


def configure_logging(level: int = logging.INFO) -> None:
    """Configure minimal application logging without recording user input bodies."""

    handler = logging.StreamHandler()
    handler.addFilter(RedactionFilter())
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
