"""Repository-local wrapper for the evaluation CLI."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from venoxai_auditor.cli import evaluation_main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(evaluation_main())

