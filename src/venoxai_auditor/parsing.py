"""Reusable structured-output parsing and Pydantic validation."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from venoxai_auditor.exceptions import StructuredOutputError

ModelT = TypeVar("ModelT", bound=BaseModel)
FENCE_PATTERN = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


def remove_markdown_fences(text: str) -> str:
    """Remove one accidental outer JSON code fence without altering JSON content."""

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = FENCE_PATTERN.sub("", cleaned).strip()
    return cleaned


def parse_structured_output(text: str, model_type: type[ModelT]) -> ModelT:
    """Parse JSON and validate it against a strict Pydantic schema."""

    cleaned = remove_markdown_fences(text)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise StructuredOutputError(
            f"Provider returned invalid JSON at line {exc.lineno}, column {exc.colno}."
        ) from exc
    try:
        return model_type.model_validate(payload)
    except ValidationError as exc:
        summary = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()[:5]
        )
        raise StructuredOutputError(f"Provider output failed schema validation: {summary}") from exc

