"""Evaluation suite runner for synthetic, sanitized benchmark cases."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from venoxai_auditor.evaluation.metrics import build_evaluation_result
from venoxai_auditor.orchestrator import AuditOrchestrator
from venoxai_auditor.schemas import EvaluationCase, EvaluationResult, EvaluationSuiteResult


def load_cases(examples_dir: str | Path) -> list[EvaluationCase]:
    """Load benchmark cases in stable filename order."""

    directory = Path(examples_dir)
    cases = [
        EvaluationCase.model_validate(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted(directory.glob("*.json"))
    ]
    if len(cases) < 6:
        raise ValueError("The evaluation suite requires at least six synthetic cases.")
    return cases


def run_evaluation_suite(
    orchestrator: AuditOrchestrator, cases: list[EvaluationCase]
) -> EvaluationSuiteResult:
    """Run both approaches for every case and aggregate without overclaiming."""

    results: list[EvaluationResult] = []
    rows: list[dict[str, str | int | float | None]] = []
    for case in cases:
        multi = orchestrator.run_multi_agent(case.business_input)
        baseline = orchestrator.run_baseline(case.business_input)
        result = build_evaluation_result(
            case_id=case.case_id,
            expected_issues=case.expected_issues,
            human_acceptance_score=case.human_acceptance_score,
            multi_report=multi,
            baseline_report=baseline,
        )
        results.append(result)
        rows.extend(_rows_for_result(result))
    conclusion = _suite_conclusion(results)
    return EvaluationSuiteResult(
        mode=orchestrator.provider.label,
        case_results=results,
        aggregate_table=rows,
        conclusion=conclusion,
    )


def _rows_for_result(result: EvaluationResult) -> list[dict[str, str | int | float | None]]:
    rows = []
    for approach, metrics in (
        ("multi_agent", result.multi_agent_metrics),
        ("single_agent", result.baseline_metrics),
    ):
        rows.append(
            {
                "case_id": result.case_id,
                "approach": approach,
                "evidence_support_rate": metrics.evidence_support_rate,
                "expected_issue_recall": metrics.expected_issue_recall,
                "unsupported_claim_count": metrics.unsupported_claim_count,
                "duplicate_finding_count": metrics.duplicate_finding_count,
                "critic_rejection_count": metrics.critic_rejection_count,
                "critic_revision_count": metrics.critic_revision_count,
                "final_finding_count": metrics.final_finding_count,
                "actionability_score": metrics.actionability_score,
                "causal_overstatement_count": metrics.causal_overstatement_count,
                "human_acceptance_score": metrics.human_acceptance_score,
                "runtime_seconds": metrics.runtime_seconds,
                "estimated_api_cost_usd": metrics.estimated_api_cost_usd,
            }
        )
    return rows


def _suite_conclusion(results: list[EvaluationResult]) -> str:
    multi_support = mean(r.multi_agent_metrics.evidence_support_rate for r in results)
    baseline_support = mean(r.baseline_metrics.evidence_support_rate for r in results)
    multi_recall = mean(r.multi_agent_metrics.expected_issue_recall for r in results)
    baseline_recall = mean(r.baseline_metrics.expected_issue_recall for r in results)
    if multi_support > baseline_support or multi_recall > baseline_recall:
        return (
            "Across this synthetic suite, the multi-agent workflow measured an advantage in at least "
            "one preregistered metric. This result is descriptive, mock-mode-specific, and not evidence "
            "of general superiority."
        )
    return (
        "Across this synthetic suite, the measured support and recall metrics do not establish that "
        "the multi-agent workflow is better than the single-agent baseline."
    )

