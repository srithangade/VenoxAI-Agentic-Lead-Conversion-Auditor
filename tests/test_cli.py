"""End-to-end offline CLI and evaluation export tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from venoxai_auditor.cli import audit_main, evaluation_main

ROOT = Path(__file__).resolve().parents[1]


def test_audit_cli_exports_json(tmp_path, capsys) -> None:
    output = tmp_path / "audit.json"
    markdown = tmp_path / "audit.md"
    code = audit_main(
        [
            "--sample",
            "restaurant",
            "--mode",
            "mock",
            "--output",
            str(output),
            "--markdown",
            str(markdown),
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "Audit completed" in captured.out
    assert json.loads(output.read_text(encoding="utf-8"))["multi_agent_report"]
    assert "Pending review" in markdown.read_text(encoding="utf-8")


def test_repository_cli_wrapper_executes_offline() -> None:
    result = subprocess.run(
        [sys.executable, "run_audit.py", "--sample", "hvac_company", "--mode", "mock"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "North Ridge Climate Works" in result.stdout
    assert "Human-review status: Pending review" in result.stdout


def test_evaluation_cli_runs_six_cases(tmp_path, capsys) -> None:
    output = tmp_path / "evaluation.json"
    code = evaluation_main(["--mode", "mock", "--output", str(output)])
    captured = capsys.readouterr()
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert code == 0
    assert "6 synthetic cases" in captured.out
    assert len(saved["case_results"]) == 6
    assert "do not establish" in saved["conclusion"]


def test_cli_fails_cleanly_for_missing_input(capsys) -> None:
    code = audit_main(["--sample", "does_not_exist", "--mode", "mock"])
    captured = capsys.readouterr()
    assert code == 1
    assert "Input file not found" in captured.err

