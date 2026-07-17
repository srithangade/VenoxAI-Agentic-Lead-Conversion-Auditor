"""Rule-based comparison metrics with no hidden model grader."""

from __future__ import annotations

import re
from collections.abc import Sequence

from venoxai_auditor.evaluation.matching import jaccard, overlap
from venoxai_auditor.schemas import (
    AuditReport,
    BaselineAuditReport,
    ConversionFinding,
    EvaluationMetrics,
    EvaluationResult,
)

CAUSAL_PATTERN = re.compile(
    r"\b(causes?|caused|guarantees?|will (?:increase|decrease|double)|"
    r"lost revenue|costs? the business|responsible for)\b",
    re.IGNORECASE,
)


def build_evaluation_result(
    *,
    case_id: str,
    expected_issues: Sequence[str],
    human_acceptance_score: float | None,
    multi_report: AuditReport,
    baseline_report: BaselineAuditReport,
) -> EvaluationResult:
    """Calculate metrics over final outputs from both approaches."""

    multi_metrics = calculate_metrics(
        findings=multi_report.validated_findings,
        evidence_ids={item.evidence_id for item in multi_report.evidence.items},
        expected_issues=expected_issues,
        runtime_seconds=multi_report.runtime_seconds,
        model_usage=multi_report.model_usage,
        critic_rejections=len(multi_report.rejected_finding_ids),
        critic_revisions=sum(
            review.status.value == "revise" for review in multi_report.critic_reviews.reviews
        ),
        human_acceptance_score=human_acceptance_score,
    )
    baseline_metrics = calculate_metrics(
        findings=baseline_report.findings,
        evidence_ids={item.evidence_id for item in baseline_report.evidence.items},
        expected_issues=expected_issues,
        runtime_seconds=baseline_report.runtime_seconds,
        model_usage=baseline_report.model_usage,
        critic_rejections=0,
        critic_revisions=0,
        human_acceptance_score=human_acceptance_score,
    )
    return EvaluationResult(
        case_id=case_id,
        multi_agent_metrics=multi_metrics,
        baseline_metrics=baseline_metrics,
        multi_agent_report=multi_report,
        baseline_report=baseline_report,
        conclusion=_comparison_conclusion(multi_metrics, baseline_metrics),
    )


def calculate_metrics(
    *,
    findings: Sequence[ConversionFinding],
    evidence_ids: set[str],
    expected_issues: Sequence[str],
    runtime_seconds: float,
    model_usage,
    critic_rejections: int,
    critic_revisions: int,
    human_acceptance_score: float | None,
) -> EvaluationMetrics:
    """Calculate all required metrics for one approach."""

    support_flags = [
        bool(finding.supporting_evidence_ids)
        and all(item in evidence_ids for item in finding.supporting_evidence_ids)
        for finding in findings
    ]
    support_rate = sum(support_flags) / len(findings) if findings else 1.0
    unsupported = sum(not flag for flag in support_flags)
    recall = _expected_recall(findings, expected_issues)
    duplicates = _duplicate_count(findings)
    causal = sum(
        bool(
            CAUSAL_PATTERN.search(
                f"{finding.issue} {finding.recommendation} {finding.reasoning_summary}"
            )
        )
        for finding in findings
    )
    actionability = _actionability(findings, support_flags)
    if human_acceptance_score is None:
        acceptance = max(0.0, min(1.0, (support_rate + actionability) / 2 - 0.1 * causal))
        acceptance_source = "simulated"
    else:
        acceptance = human_acceptance_score
        acceptance_source = "manual"
    return EvaluationMetrics(
        evidence_support_rate=support_rate,
        unsupported_claim_count=unsupported,
        expected_issue_recall=recall,
        duplicate_finding_count=duplicates,
        critic_rejection_count=critic_rejections,
        critic_revision_count=critic_revisions,
        final_finding_count=len(findings),
        human_acceptance_score=acceptance,
        human_acceptance_source=acceptance_source,
        runtime_seconds=runtime_seconds,
        model_usage=model_usage,
        estimated_api_cost_usd=model_usage.estimated_cost_usd,
        actionability_score=actionability,
        causal_overstatement_count=causal,
    )


def _expected_recall(
    findings: Sequence[ConversionFinding], expected_issues: Sequence[str]
) -> float:
    if not expected_issues:
        return 1.0
    finding_texts = [
        f"{finding.category.value} {finding.issue} {finding.recommendation}"
        for finding in findings
    ]
    hits = sum(
        any(overlap(expected, finding_text) >= 0.5 for finding_text in finding_texts)
        for expected in expected_issues
    )
    return hits / len(expected_issues)


def _duplicate_count(findings: Sequence[ConversionFinding]) -> int:
    duplicates = 0
    for index, finding in enumerate(findings):
        if any(jaccard(finding.issue, prior.issue) >= 0.7 for prior in findings[:index]):
            duplicates += 1
    return duplicates


def _actionability(findings: Sequence[ConversionFinding], support_flags: Sequence[bool]) -> float:
    if not findings:
        return 0.0
    score = 0
    for finding, supported in zip(findings, support_flags, strict=True):
        score += len(finding.issue.split()) >= 5
        score += len(finding.recommendation.split()) >= 6
        score += len(finding.metric_to_track.split()) >= 2
        score += supported
    return score / (len(findings) * 4)


def _comparison_conclusion(multi: EvaluationMetrics, baseline: EvaluationMetrics) -> str:
    differences: list[str] = []
    if multi.evidence_support_rate > baseline.evidence_support_rate:
        differences.append("higher evidence support")
    if multi.expected_issue_recall > baseline.expected_issue_recall:
        differences.append("higher expected-issue recall")
    if multi.actionability_score > baseline.actionability_score:
        differences.append("higher rule-based actionability")
    if multi.causal_overstatement_count < baseline.causal_overstatement_count:
        differences.append("fewer causal overstatements")
    if not differences:
        return (
            "The measured metrics do not establish a multi-agent advantage for this case; "
            "review the full outputs and runtime tradeoff."
        )
    return "The multi-agent output measured " + ", ".join(differences) + " for this case."

