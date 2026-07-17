"""Shared synthetic fixtures for offline tests."""

from __future__ import annotations

import pytest

from venoxai_auditor.schemas import BusinessInput, Industry


@pytest.fixture
def business() -> BusinessInput:
    return BusinessInput(
        business_name="Synthetic Test Studio",
        industry=Industry.OTHER,
        website_text=(
            "Verified reviews are displayed. Online booking is not available. "
            "Contact us to learn more."
        ),
        crm_notes="The team does not use a CRM and records inquiries in a spreadsheet.",
        lead_process_notes=(
            "Follow-up is not tracked. No confirmation message is sent. "
            "Response time is sometimes two business days."
        ),
        expected_issues=["appointment booking", "untracked follow-up"],
        privacy_acknowledgement=True,
    )

