"""Pydantic contract and privacy-guardrail tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from venoxai_auditor.logging_config import redact_sensitive_text
from venoxai_auditor.schemas import (
    BusinessInput,
    CriticReview,
    CriticStatus,
    EvidenceCategory,
    EvidenceCollection,
    EvidenceItem,
    Industry,
    ModelUsage,
)


def test_business_input_requires_privacy_acknowledgement() -> None:
    with pytest.raises(ValidationError, match="Privacy acknowledgement"):
        BusinessInput(
            business_name="Synthetic Company",
            industry=Industry.OTHER,
            website_text="This is long enough synthetic website text for testing.",
            privacy_acknowledgement=False,
        )


def test_business_input_rejects_missing_required_fields() -> None:
    with pytest.raises(ValidationError):
        BusinessInput.model_validate({"privacy_acknowledgement": True})


def test_evidence_ids_must_be_unique() -> None:
    item = EvidenceItem(
        evidence_id="E001",
        source="website_text",
        category=EvidenceCategory.CONTACT_PROCESS,
        exact_quote="Call for help.",
        observation="The website provides a call channel.",
        confidence=0.9,
    )
    with pytest.raises(ValidationError, match="unique"):
        EvidenceCollection(items=[item, item])


def test_model_usage_total_is_derived_and_addable() -> None:
    first = ModelUsage(input_tokens=10, output_tokens=5, calls=1, source="mock")
    second = ModelUsage(input_tokens=4, output_tokens=6, calls=1, source="mock")
    combined = first + second
    assert first.total_tokens == 15
    assert combined.total_tokens == 25
    assert combined.calls == 2


def test_revision_requires_revised_finding() -> None:
    with pytest.raises(ValidationError, match="revised_finding"):
        CriticReview(
            finding_id="F001",
            status=CriticStatus.REVISE,
            explanation="The language needs to be narrowed.",
            critic_confidence=0.9,
        )


def test_log_redaction_removes_contact_details_and_keys() -> None:
    message = "Contact person@example.org or 856-555-0199 with sk-ant-secretvalue"
    redacted = redact_sensitive_text(message)
    assert "person@example.org" not in redacted
    assert "856-555-0199" not in redacted
    assert "sk-ant-secretvalue" not in redacted
    assert redacted.count("[REDACTED_") == 3

