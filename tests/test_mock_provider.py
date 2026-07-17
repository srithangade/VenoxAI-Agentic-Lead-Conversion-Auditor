"""Determinism and critic-safety tests for offline mode."""

from __future__ import annotations

from venoxai_auditor.prompts.evidence import SYSTEM_PROMPT
from venoxai_auditor.providers.mock_provider import MockProvider
from venoxai_auditor.schemas import (
    BusinessInput,
    ConversionAnalysis,
    ConversionFinding,
    CriticAgentInput,
    CriticReviewCollection,
    CriticStatus,
    EvidenceCategory,
    EvidenceCollection,
    EvidenceItem,
    Severity,
)


def _evidence() -> EvidenceCollection:
    return EvidenceCollection(
        items=[
            EvidenceItem(
                evidence_id="E001",
                source="website_text",
                category=EvidenceCategory.CONTACT_PROCESS,
                exact_quote="Customers can only call.",
                observation="The website states that calling is the only channel.",
                confidence=0.98,
            )
        ],
        mock_generated=True,
    )


def _finding(
    *,
    finding_id: str = "F001",
    evidence_ids: list[str] | None = None,
    issue: str = "The contact process has only one available inquiry channel.",
    recommendation: str = "Add a short inquiry form and retain the existing phone option.",
) -> ConversionFinding:
    return ConversionFinding(
        finding_id=finding_id,
        category=EvidenceCategory.CONTACT_PROCESS,
        issue=issue,
        supporting_evidence_ids=["E001"] if evidence_ids is None else evidence_ids,
        recommendation=recommendation,
        metric_to_track="Completed inquiries per week",
        severity=Severity.MEDIUM,
        confidence=0.8,
        reasoning_summary="The recommendation is directly bounded by the quoted contact process.",
    )


def test_mock_provider_is_deterministic(business: BusinessInput) -> None:
    first = MockProvider().generate(
        agent_name="evidence",
        system_prompt=SYSTEM_PROMPT,
        payload=business,
        output_model=EvidenceCollection,
    )
    second = MockProvider().generate(
        agent_name="evidence",
        system_prompt=SYSTEM_PROMPT,
        payload=business,
        output_model=EvidenceCollection,
    )
    assert first.output == second.output
    assert first.usage == second.usage


def test_mock_evidence_preserves_exact_quotes(business: BusinessInput) -> None:
    result = MockProvider().generate(
        agent_name="evidence",
        system_prompt=SYSTEM_PROMPT,
        payload=business,
        output_model=EvidenceCollection,
    )
    sources = {
        "website_text": business.website_text,
        "crm_notes": business.crm_notes or "",
        "lead_process_notes": business.lead_process_notes or "",
    }
    assert result.output.items
    assert all(item.exact_quote in sources[item.source] for item in result.output.items)


def test_critic_rejects_unsupported_reference() -> None:
    analysis = ConversionAnalysis(findings=[_finding(evidence_ids=["E999"])])
    result = MockProvider().generate(
        agent_name="critic",
        system_prompt="critic",
        payload=CriticAgentInput(evidence=_evidence(), analysis=analysis),
        output_model=CriticReviewCollection,
    )
    review = result.output.reviews[0]
    assert review.status == CriticStatus.REJECTED
    assert review.missing_evidence


def test_critic_rejects_causal_overstatement() -> None:
    analysis = ConversionAnalysis(
        findings=[
            _finding(issue="The phone-only contact process causes lost revenue for the business.")
        ]
    )
    result = MockProvider().generate(
        agent_name="critic",
        system_prompt="critic",
        payload=CriticAgentInput(evidence=_evidence(), analysis=analysis),
        output_model=CriticReviewCollection,
    )
    assert result.output.reviews[0].status == CriticStatus.REJECTED
    assert "causal" in result.output.reviews[0].explanation


def test_critic_revises_absolute_wording() -> None:
    analysis = ConversionAnalysis(
        findings=[
            _finding(
                issue="The current channel blocks all prospects from completing an inquiry.",
                recommendation="Add a form to guarantee a more reliable inquiry path.",
            )
        ]
    )
    result = MockProvider().generate(
        agent_name="critic",
        system_prompt="critic",
        payload=CriticAgentInput(evidence=_evidence(), analysis=analysis),
        output_model=CriticReviewCollection,
    )
    review = result.output.reviews[0]
    assert review.status == CriticStatus.REVISE
    assert review.revised_finding is not None
    assert "all prospects" not in review.revised_finding.issue
    assert "guarantee" not in review.revised_finding.recommendation


def test_critic_rejects_duplicate_findings() -> None:
    second = _finding(finding_id="F002")
    analysis = ConversionAnalysis(findings=[_finding(), second])
    result = MockProvider().generate(
        agent_name="critic",
        system_prompt="critic",
        payload=CriticAgentInput(evidence=_evidence(), analysis=analysis),
        output_model=CriticReviewCollection,
    )
    assert [review.status for review in result.output.reviews] == [
        CriticStatus.APPROVED,
        CriticStatus.REJECTED,
    ]

