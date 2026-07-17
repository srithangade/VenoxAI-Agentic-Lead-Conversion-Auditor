"""Workflow ordering, validation, critic gating, and export tests."""

from __future__ import annotations

import json

import pytest

from venoxai_auditor.config import ProviderMode, Settings
from venoxai_auditor.exceptions import EvidenceValidationError
from venoxai_auditor.orchestrator import (
    AuditOrchestrator,
    apply_critic_decisions,
    validate_evidence_quotes,
)
from venoxai_auditor.providers.mock_provider import MockProvider
from venoxai_auditor.report_builder import report_to_markdown, save_model_json
from venoxai_auditor.schemas import (
    BusinessInput,
    ConversionAnalysis,
    ConversionFinding,
    CriticReview,
    CriticReviewCollection,
    CriticStatus,
    EvidenceCategory,
    EvidenceCollection,
    EvidenceItem,
    Severity,
)


def _finding() -> ConversionFinding:
    return ConversionFinding(
        finding_id="F001",
        category=EvidenceCategory.FOLLOW_UP,
        issue="Follow-up is not tracked as a repeatable process.",
        supporting_evidence_ids=["E001"],
        recommendation="Define a follow-up owner, due date, and outcome status.",
        metric_to_track="Follow-up completion rate",
        severity=Severity.HIGH,
        confidence=0.9,
        reasoning_summary="Evidence E001 directly says that follow-up is not tracked.",
    )


def test_orchestrator_order_and_human_review_default(business: BusinessInput) -> None:
    provider = MockProvider()
    orchestrator = AuditOrchestrator(provider, Settings(mode=ProviderMode.MOCK))
    bundle = orchestrator.run(business, case_id="test_case")
    assert provider.call_log == ["evidence", "conversion", "critic", "baseline"]
    assert bundle.multi_agent_report.execution_trace == [
        "input_validated",
        "evidence_agent",
        "evidence_validated",
        "conversion_analyst",
        "critic_agent",
        "critic_decisions_applied",
        "validated_report_built",
        "human_review_pending",
    ]
    assert bundle.multi_agent_report.human_review_status.value == "Pending review"
    assert bundle.multi_agent_report.external_actions_performed is False


def test_analyst_references_only_existing_evidence(business: BusinessInput) -> None:
    report = AuditOrchestrator.from_settings(Settings()).run_multi_agent(business)
    evidence_ids = {item.evidence_id for item in report.evidence.items}
    assert all(
        set(finding.supporting_evidence_ids) <= evidence_ids
        for finding in report.analyst_findings.findings
    )


def test_quote_validation_rejects_invented_quote(business: BusinessInput) -> None:
    evidence = EvidenceCollection(
        items=[
            EvidenceItem(
                evidence_id="E001",
                source="website_text",
                category=EvidenceCategory.CONTACT_PROCESS,
                exact_quote="This quote was invented.",
                observation="An invented observation is invalid.",
                confidence=0.8,
            )
        ]
    )
    with pytest.raises(EvidenceValidationError, match="E001"):
        validate_evidence_quotes(business, evidence)


def test_missing_critic_review_excludes_finding() -> None:
    validated, rejected, errors = apply_critic_decisions(
        ConversionAnalysis(findings=[_finding()]), CriticReviewCollection(reviews=[])
    )
    assert validated == []
    assert rejected == ["F001"]
    assert "omitted" in errors[0]


def test_approved_critic_review_creates_validated_finding() -> None:
    validated, rejected, errors = apply_critic_decisions(
        ConversionAnalysis(findings=[_finding()]),
        CriticReviewCollection(
            reviews=[
                CriticReview(
                    finding_id="F001",
                    status=CriticStatus.APPROVED,
                    explanation="The finding is supported and measurable.",
                    critic_confidence=0.95,
                )
            ]
        ),
    )
    assert len(validated) == 1
    assert validated[0].critic_status == CriticStatus.APPROVED
    assert not rejected and not errors


def test_json_and_markdown_exports(tmp_path, business: BusinessInput) -> None:
    bundle = AuditOrchestrator.from_settings(Settings()).run(business)
    path = save_model_json(bundle, tmp_path / "result.json")
    saved = json.loads(path.read_text(encoding="utf-8"))
    markdown = report_to_markdown(bundle.multi_agent_report)
    assert saved["multi_agent_report"]["business_name"] == business.business_name
    assert "Human-review status" in markdown
    assert "External actions performed: **false**" in markdown

