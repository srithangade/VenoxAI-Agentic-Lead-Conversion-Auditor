"""Command-line entry points for audits and the synthetic evaluation suite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from venoxai_auditor.config import Settings
from venoxai_auditor.evaluation.evaluator import load_cases, run_evaluation_suite
from venoxai_auditor.exceptions import AuditorError
from venoxai_auditor.orchestrator import AuditOrchestrator
from venoxai_auditor.report_builder import report_to_markdown, save_model_json
from venoxai_auditor.schemas import BusinessInput, EvaluationCase

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXAMPLES = PROJECT_ROOT / "examples"


def audit_main(argv: list[str] | None = None) -> int:
    """Run one multi-agent audit and its one-call baseline comparator."""

    parser = argparse.ArgumentParser(description="Run a review-only lead conversion audit.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample", help="Synthetic sample case ID, such as restaurant.")
    source.add_argument("--input", type=Path, help="BusinessInput or EvaluationCase JSON file.")
    parser.add_argument("--mode", choices=["mock", "anthropic"], default="mock")
    parser.add_argument("--output", type=Path, help="Optional path for the full JSON bundle.")
    parser.add_argument("--markdown", type=Path, help="Optional path for the validated Markdown report.")
    args = parser.parse_args(argv)
    try:
        business, case_id = _load_business(args.sample, args.input)
        settings = Settings.from_env(args.mode)
        bundle = AuditOrchestrator.from_settings(settings).run(business, case_id=case_id)
        if args.output:
            save_model_json(bundle, args.output)
        if args.markdown:
            args.markdown.parent.mkdir(parents=True, exist_ok=True)
            args.markdown.write_text(
                report_to_markdown(bundle.multi_agent_report), encoding="utf-8"
            )
        _print_audit_summary(bundle)
        return 0
    except (AuditorError, ValidationError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Audit failed: {exc}", file=sys.stderr)
        return 1


def evaluation_main(argv: list[str] | None = None) -> int:
    """Run the complete synthetic benchmark suite."""

    parser = argparse.ArgumentParser(description="Compare both audit approaches.")
    parser.add_argument("--mode", choices=["mock", "anthropic"], default="mock")
    parser.add_argument("--examples", type=Path, default=DEFAULT_EXAMPLES)
    parser.add_argument("--output", type=Path, help="Optional path for suite JSON.")
    args = parser.parse_args(argv)
    try:
        settings = Settings.from_env(args.mode)
        cases = load_cases(args.examples)
        suite = run_evaluation_suite(AuditOrchestrator.from_settings(settings), cases)
        if args.output:
            save_model_json(suite, args.output)
        print(f"Evaluation completed: {len(suite.case_results)} synthetic cases")
        print(suite.conclusion)
        print("case                 approach      support  recall  findings  runtime")
        for row in suite.aggregate_table:
            print(
                f"{str(row['case_id']):20} {str(row['approach']):13} "
                f"{float(row['evidence_support_rate']):7.2f} "
                f"{float(row['expected_issue_recall']):7.2f} "
                f"{int(row['final_finding_count']):8d} "
                f"{float(row['runtime_seconds']):8.4f}"
            )
        return 0
    except (AuditorError, ValidationError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"Evaluation failed: {exc}", file=sys.stderr)
        return 1


def _load_business(sample: str | None, input_path: Path | None) -> tuple[BusinessInput, str]:
    path = DEFAULT_EXAMPLES / f"{sample}.json" if sample else input_path
    if path is None or not path.is_file():
        raise ValueError(f"Input file not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "business_input" in payload:
        case = EvaluationCase.model_validate(payload)
        business = case.business_input.model_copy(update={"expected_issues": case.expected_issues})
        return business, case.case_id
    business = BusinessInput.model_validate(payload)
    return business, path.stem


def _print_audit_summary(bundle) -> None:
    multi = bundle.multi_agent_report
    baseline = bundle.baseline_report
    print(f"Audit completed for {multi.business_name}")
    print(f"Run ID: {multi.run_id}")
    print(f"Mode: {multi.provider_mode} (mock-generated: {multi.mock_generated})")
    print(
        f"Multi-agent: {len(multi.evidence.items)} evidence items, "
        f"{len(multi.validated_findings)} validated findings, "
        f"{len(multi.rejected_finding_ids)} rejected"
    )
    print(f"Single-agent baseline: {len(baseline.findings)} findings")
    print(f"Human-review status: {multi.human_review_status.value}")
    print(bundle.comparison.conclusion)

