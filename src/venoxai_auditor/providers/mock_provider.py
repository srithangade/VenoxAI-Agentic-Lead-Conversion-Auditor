"""Deterministic offline provider built from explicit, inspectable rules."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import TypeVar, cast

from pydantic import BaseModel

from venoxai_auditor.providers.base import ModelProvider, ProviderResult
from venoxai_auditor.schemas import (
    BaselineAgentOutput,
    BusinessInput,
    ConversionAnalysis,
    ConversionFinding,
    CriticAgentInput,
    CriticReview,
    CriticReviewCollection,
    CriticStatus,
    EvidenceCategory,
    EvidenceCollection,
    EvidenceItem,
    ModelUsage,
    Severity,
)

OutputT = TypeVar("OutputT", bound=BaseModel)
HARD_CAUSAL_PATTERN = re.compile(
    r"\b(causes?|caused|will (?:increase|decrease|double)|lost revenue|"
    r"costs? the business|responsible for)\b",
    re.IGNORECASE,
)

CATEGORY_KEYWORDS: tuple[tuple[EvidenceCategory, tuple[str, ...]], ...] = (
    (EvidenceCategory.APPOINTMENT_BOOKING, ("appointment", "book", "booking", "reservation")),
    (EvidenceCategory.QUOTE_REQUEST, ("quote", "estimate", "project photos")),
    (EvidenceCategory.CRM_USAGE, ("crm", "spreadsheet", "lead record", "pipeline")),
    (EvidenceCategory.FOLLOW_UP, ("follow up", "follow-up", "followup", "reminder")),
    (EvidenceCategory.RESPONSE_TIME, ("response", "respond", "hours", "days", "voicemail")),
    (EvidenceCategory.MOBILE, ("mobile", "phone screen", "responsive")),
    (EvidenceCategory.TRUST_SIGNAL, ("review", "testimonial", "licensed", "insured", "rating")),
    (EvidenceCategory.LEAD_CAPTURE, ("form", "capture", "newsletter", "email address")),
    (EvidenceCategory.AUTOMATION, ("automatic", "automation", "manually", "manual")),
    (
        EvidenceCategory.CUSTOMER_COMMUNICATION,
        ("confirmation", "customer", "status update", "message"),
    ),
    (EvidenceCategory.CALL_TO_ACTION, ("call to action", "contact us", "learn more", "get started")),
    (EvidenceCategory.CONTACT_PROCESS, ("contact", "call", "email", "phone", "inquiry")),
)

NEGATIVE_MARKERS = (
    " no ",
    " not ",
    "never",
    "only",
    "manual",
    "spreadsheet",
    "voicemail",
    "unclear",
    "generic",
    "within 48",
    "two business days",
    "2 business days",
    "customers call again",
    "walk-ins",
    "sometimes",
)

TEMPLATES: dict[EvidenceCategory, tuple[str, str, str, Severity]] = {
    EvidenceCategory.CALL_TO_ACTION: (
        "The primary call to action is not specific about the next step or expected outcome.",
        "Replace the generic prompt with one task-specific action and state what happens after submission.",
        "Primary CTA click-through rate",
        Severity.MEDIUM,
    ),
    EvidenceCategory.CONTACT_PROCESS: (
        "The contact process depends on a limited channel or leaves the next step unclear.",
        "Offer a short, clearly labeled inquiry path and explain the expected response window.",
        "Completed inquiries divided by contact-page visits",
        Severity.HIGH,
    ),
    EvidenceCategory.APPOINTMENT_BOOKING: (
        "The appointment flow requires an offline or staff-mediated step.",
        "Test a self-service booking option while retaining the current assisted channel.",
        "Booking completion rate",
        Severity.HIGH,
    ),
    EvidenceCategory.QUOTE_REQUEST: (
        "The quote-request flow asks prospects to switch channels or lacks structured intake.",
        "Add a concise quote form that collects project type, timing, and preferred contact method.",
        "Qualified quote requests per week",
        Severity.HIGH,
    ),
    EvidenceCategory.TRUST_SIGNAL: (
        "Relevant trust information is absent or not visible at the decision point described.",
        "Place verifiable credentials or review evidence beside the inquiry action.",
        "Inquiry conversion rate on pages with trust signals",
        Severity.MEDIUM,
    ),
    EvidenceCategory.LEAD_CAPTURE: (
        "The lead-capture form does not collect enough structured context for efficient follow-up.",
        "Collect only the minimum fields needed to route and prioritize the inquiry.",
        "Form completion rate and qualified-lead rate",
        Severity.MEDIUM,
    ),
    EvidenceCategory.FOLLOW_UP: (
        "Follow-up is inconsistent or not tracked as a repeatable process.",
        "Define a documented follow-up cadence with an owner, due date, and outcome status.",
        "Percentage of new leads followed up within the target window",
        Severity.HIGH,
    ),
    EvidenceCategory.CRM_USAGE: (
        "Lead status is stored in a system that does not provide a consistent pipeline view.",
        "Pilot a minimal pipeline with stages, owner, next action, and last-contact date.",
        "Percentage of open leads with a documented next action",
        Severity.MEDIUM,
    ),
    EvidenceCategory.AUTOMATION: (
        "A repetitive lead-handling step is performed manually.",
        "Automate only the acknowledgment or task-creation step, retaining human approval for outreach.",
        "Median time from inquiry to acknowledgment",
        Severity.MEDIUM,
    ),
    EvidenceCategory.MOBILE: (
        "The supplied text indicates a possible mobile usability barrier.",
        "Run a device-based usability check and simplify the affected interaction if confirmed.",
        "Mobile inquiry completion rate",
        Severity.MEDIUM,
    ),
    EvidenceCategory.RESPONSE_TIME: (
        "The stated response process may leave high-intent inquiries waiting.",
        "Set a measurable response-time target and assign backup coverage for unanswered inquiries.",
        "Median first-response time",
        Severity.HIGH,
    ),
    EvidenceCategory.CUSTOMER_COMMUNICATION: (
        "Prospects do not consistently receive a confirmation or next-step update.",
        "Send a consent-aware acknowledgment that confirms receipt and sets a response expectation.",
        "Percentage of inquiries receiving an acknowledgment",
        Severity.MEDIUM,
    ),
}


class MockProvider(ModelProvider):
    """Provide deterministic outputs so reviewers can inspect the whole system offline."""

    label = "mock-rules-v1"
    is_mock = True

    def __init__(self, max_findings: int = 12) -> None:
        self.max_findings = max_findings
        self.call_log: list[str] = []

    def generate(
        self,
        *,
        agent_name: str,
        system_prompt: str,
        payload: BaseModel,
        output_model: type[OutputT],
    ) -> ProviderResult[OutputT]:
        del system_prompt
        self.call_log.append(agent_name)
        if agent_name == "evidence":
            output = self._evidence(cast(BusinessInput, payload))
        elif agent_name == "conversion":
            output = self._analysis(cast(EvidenceCollection, payload))
        elif agent_name == "critic":
            output = self._critic(cast(CriticAgentInput, payload))
        elif agent_name == "baseline":
            business = cast(BusinessInput, payload)
            evidence = self._evidence(business)
            analysis = self._analysis(evidence)
            output = BaselineAgentOutput(evidence=evidence, findings=analysis.findings)
        else:
            raise ValueError(f"Unknown mock agent: {agent_name}")
        if not isinstance(output, output_model):
            output = output_model.model_validate(output.model_dump())
        token_estimate = max(1, len(payload.model_dump_json()) // 4)
        output_estimate = max(1, len(output.model_dump_json()) // 4)
        return ProviderResult(
            output=cast(OutputT, output),
            usage=ModelUsage(
                input_tokens=token_estimate,
                output_tokens=output_estimate,
                calls=1,
                estimated_cost_usd=None,
                source="mock",
            ),
        )

    def _evidence(self, business: BusinessInput) -> EvidenceCollection:
        items: list[EvidenceItem] = []
        sources = (
            ("website_text", business.website_text),
            ("crm_notes", business.crm_notes),
            ("lead_process_notes", business.lead_process_notes),
        )
        for source, text in sources:
            if not text:
                continue
            for quote in _sentences(text):
                category = _categorize(quote)
                if category is None:
                    continue
                items.append(
                    EvidenceItem(
                        evidence_id=f"E{len(items) + 1:03d}",
                        source=source,
                        category=category,
                        exact_quote=quote,
                        observation=f"The supplied {source} explicitly states this {category.value.lower()} detail.",
                        confidence=0.98,
                    )
                )
                if len(items) >= 30:
                    break
        return EvidenceCollection(
            items=items,
            provider_label=self.label,
            mock_generated=True,
        )

    def _analysis(self, evidence: EvidenceCollection) -> ConversionAnalysis:
        findings: list[ConversionFinding] = []
        seen_categories: set[EvidenceCategory] = set()
        for item in evidence.items:
            normalized = f" {item.exact_quote.lower()} "
            if not any(marker in normalized for marker in NEGATIVE_MARKERS):
                continue
            if item.category in seen_categories:
                continue
            issue, recommendation, metric, severity = TEMPLATES[item.category]
            findings.append(
                ConversionFinding(
                    finding_id=f"F{len(findings) + 1:03d}",
                    category=item.category,
                    issue=issue,
                    supporting_evidence_ids=[item.evidence_id],
                    recommendation=recommendation,
                    metric_to_track=metric,
                    severity=severity,
                    confidence=0.87,
                    reasoning_summary=(
                        f"Evidence {item.evidence_id} directly describes the current process; "
                        "the recommendation is a bounded test, not a causal or revenue claim."
                    ),
                )
            )
            seen_categories.add(item.category)
            if len(findings) >= self.max_findings:
                break
        return ConversionAnalysis(
            findings=findings,
            provider_label=self.label,
            mock_generated=True,
        )

    def _critic(self, critic_input: CriticAgentInput) -> CriticReviewCollection:
        analysis = critic_input.analysis
        evidence_ids = {item.evidence_id for item in critic_input.evidence.items}
        reviews: list[CriticReview] = []
        accepted_signatures: list[set[str]] = []
        for finding in analysis.findings:
            status = CriticStatus.APPROVED
            explanation = "The finding is evidence-linked, specific, measurable, and avoids causal claims."
            missing: list[str] = []
            revised: ConversionFinding | None = None
            signature = _meaningful_tokens(finding.issue)
            is_duplicate = any(_jaccard(signature, prior) >= 0.72 for prior in accepted_signatures)
            if not finding.supporting_evidence_ids:
                status = CriticStatus.REJECTED
                explanation = "The finding has no supporting evidence IDs."
                missing = ["A directly quoted evidence item supporting the issue"]
            elif any(evidence_id not in evidence_ids for evidence_id in finding.supporting_evidence_ids):
                status = CriticStatus.REJECTED
                explanation = "At least one evidence reference is unavailable to the critic."
                missing = ["A valid evidence item for every referenced ID"]
            elif HARD_CAUSAL_PATTERN.search(
                f"{finding.issue} {finding.recommendation} {finding.reasoning_summary}"
            ):
                status = CriticStatus.REJECTED
                explanation = "The finding makes a causal or revenue claim not established by evidence."
                missing = ["Independent evidence sufficient to support a causal claim"]
            elif is_duplicate:
                status = CriticStatus.REJECTED
                explanation = "The finding substantially duplicates an earlier approved finding."
            elif _needs_revision(finding):
                status = CriticStatus.REVISE
                revised = finding.model_copy(
                    update={
                        "issue": finding.issue.replace("all prospects", "some prospects"),
                        "recommendation": finding.recommendation.replace(
                            "guarantee", "test whether this improves"
                        ),
                        "confidence": min(finding.confidence, 0.75),
                    }
                )
                explanation = "Absolute wording was narrowed while preserving the supported action."
            if status != CriticStatus.REJECTED:
                accepted_signatures.append(signature)
            reviews.append(
                CriticReview(
                    finding_id=finding.finding_id,
                    status=status,
                    explanation=explanation,
                    missing_evidence=missing,
                    revised_finding=revised,
                    critic_confidence=0.96,
                )
            )
        return CriticReviewCollection(
            reviews=reviews,
            provider_label=self.label,
            mock_generated=True,
        )


def _sentences(text: str) -> Iterable[str]:
    for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", text):
        cleaned = sentence.strip()
        if len(cleaned) >= 2:
            yield cleaned


def _categorize(quote: str) -> EvidenceCategory | None:
    normalized = quote.lower()
    for category, keywords in CATEGORY_KEYWORDS:
        if any(keyword in normalized for keyword in keywords):
            return category
    return None


def _meaningful_tokens(text: str) -> set[str]:
    stop = {"the", "a", "an", "and", "or", "to", "of", "is", "are", "not", "that"}
    return {token for token in re.findall(r"[a-z]+", text.lower()) if token not in stop}


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def _needs_revision(finding: ConversionFinding) -> bool:
    text = f"{finding.issue} {finding.recommendation}".lower()
    return "all prospects" in text or "guarantee" in text
