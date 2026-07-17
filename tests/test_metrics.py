"""Transparent evaluation metric tests."""

from __future__ import annotations

from venoxai_auditor.evaluation.matching import jaccard, overlap, tokens
from venoxai_auditor.evaluation.metrics import calculate_metrics
from venoxai_auditor.schemas import (
    ConversionFinding,
    EvidenceCategory,
    ModelUsage,
    Severity,
)


def _finding(
    finding_id: str,
    issue: str,
    evidence_ids: list[str] | None = None,
) -> ConversionFinding:
    return ConversionFinding(
        finding_id=finding_id,
        category=EvidenceCategory.FOLLOW_UP,
        issue=issue,
        supporting_evidence_ids=["E001"] if evidence_ids is None else evidence_ids,
        recommendation="Define a specific follow-up owner and due date for each inquiry.",
        metric_to_track="Follow-up completion rate",
        severity=Severity.HIGH,
        confidence=0.8,
        reasoning_summary="The process note directly supports this bounded workflow interpretation.",
    )


def test_matching_is_reproducible() -> None:
    assert "follow" in tokens("The follow-up process")
    assert overlap("untracked follow up", "Follow-up is not tracked") >= 0.5
    assert jaccard("same repeated issue", "same repeated issue") == 1.0


def test_metrics_count_unsupported_duplicate_and_causal_findings() -> None:
    findings = [
        _finding("F001", "Follow-up is not tracked as a repeatable process."),
        _finding("F002", "Follow-up is not tracked as a repeatable process."),
        _finding(
            "F003",
            "The current follow-up process causes lost revenue for the business.",
            evidence_ids=["E999"],
        ),
    ]
    metrics = calculate_metrics(
        findings=findings,
        evidence_ids={"E001"},
        expected_issues=["untracked follow up"],
        runtime_seconds=0.1,
        model_usage=ModelUsage(source="mock"),
        critic_rejections=1,
        critic_revisions=0,
        human_acceptance_score=None,
    )
    assert metrics.unsupported_claim_count == 1
    assert metrics.duplicate_finding_count == 1
    assert metrics.causal_overstatement_count == 1
    assert metrics.expected_issue_recall == 1.0
    assert metrics.human_acceptance_source == "simulated"


def test_manual_human_acceptance_is_labeled() -> None:
    metrics = calculate_metrics(
        findings=[_finding("F001", "Follow-up is not tracked as a repeatable process.")],
        evidence_ids={"E001"},
        expected_issues=[],
        runtime_seconds=0,
        model_usage=ModelUsage(source="mock"),
        critic_rejections=0,
        critic_revisions=0,
        human_acceptance_score=0.7,
    )
    assert metrics.human_acceptance_score == 0.7
    assert metrics.human_acceptance_source == "manual"


def test_empty_finding_set_has_defined_metrics() -> None:
    metrics = calculate_metrics(
        findings=[],
        evidence_ids=set(),
        expected_issues=[],
        runtime_seconds=0,
        model_usage=ModelUsage(),
        critic_rejections=0,
        critic_revisions=0,
        human_acceptance_score=None,
    )
    assert metrics.evidence_support_rate == 1.0
    assert metrics.actionability_score == 0.0
    assert metrics.final_finding_count == 0

