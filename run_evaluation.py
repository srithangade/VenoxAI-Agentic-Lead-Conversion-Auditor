"""Repository-local wrapper for the evaluation CLI."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


def main() -> int:
    """Import after the source path is available for an uninstalled checkout."""

    from venoxai_auditor.cli import evaluation_main

    return evaluation_main()


if __name__ == "__main__":
    raise SystemExit(main())
