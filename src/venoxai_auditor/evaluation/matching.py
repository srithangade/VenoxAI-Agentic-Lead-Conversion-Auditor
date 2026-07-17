"""Simple, reproducible text matching used by evaluation metrics."""

from __future__ import annotations

import re

STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "for",
    "in",
    "is",
    "of",
    "on",
    "or",
    "the",
    "to",
    "with",
}


def tokens(text: str) -> set[str]:
    """Normalize a short phrase to meaningful alphabetic tokens."""

    return {
        token
        for token in re.findall(r"[a-z]+", text.lower())
        if token not in STOP_WORDS and len(token) > 1
    }


def overlap(left: str, right: str) -> float:
    """Return containment-oriented token overlap for expected-issue matching."""

    left_tokens = tokens(left)
    right_tokens = tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / min(len(left_tokens), len(right_tokens))


def jaccard(left: str, right: str) -> float:
    """Return Jaccard similarity for duplicate detection."""

    left_tokens = tokens(left)
    right_tokens = tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)

