"""Strongly typed data contracts shared across agents and evaluation code."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Confidence = Annotated[float, Field(ge=0.0, le=1.0)]
NonEmptyText = Annotated[str, Field(min_length=1)]


class StrictModel(BaseModel):
    """Base model that rejects unrecognized model output fields."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Industry(StrEnum):
    RESTAURANT = "Restaurant"
    WELLNESS = "Wellness center"
    HVAC = "HVAC company"
    UPHOLSTERY = "Upholstery business"
    PROFESSIONAL_SERVICES = "Professional services"
    RETAIL = "Local retail"
    OTHER = "Other"


class EvidenceCategory(StrEnum):
    CALL_TO_ACTION = "Call-to-action"
    CONTACT_PROCESS = "Contact process"
    APPOINTMENT_BOOKING = "Appointment booking"
    QUOTE_REQUEST = "Quote request"
    TRUST_SIGNAL = "Trust signal"
    LEAD_CAPTURE = "Lead capture"
    FOLLOW_UP = "Follow-up process"
    CRM_USAGE = "CRM usage"
    AUTOMATION = "Automation"
    MOBILE = "Mobile usability indicator"
    RESPONSE_TIME = "Response-time process"
    CUSTOMER_COMMUNICATION = "Customer communication"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CriticStatus(StrEnum):
    APPROVED = "approved"
    REVISE = "revise"
    REJECTED = "rejected"


class HumanReviewStatus(StrEnum):
    PENDING = "Pending review"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    NEEDS_REVISION = "Needs revision"


class BusinessInput(StrictModel):
    """Sanitized business material supplied by a consenting human reviewer."""

    business_name: Annotated[str, Field(min_length=2, max_length=120)] = Field(
        description="Synthetic or consented business label; avoid client-identifying data."
    )
    industry: Industry = Field(description="Business category used only for audit context.")
    website_text: Annotated[str, Field(min_length=20, max_length=50_000)] = Field(
        description="Website copy supplied by the user; version one performs no scraping."
    )
    crm_notes: Annotated[str | None, Field(max_length=10_000)] = Field(
        default=None, description="Optional sanitized CRM process notes."
    )
    lead_process_notes: Annotated[str | None, Field(max_length=10_000)] = Field(
        default=None, description="Optional sanitized lead-handling process notes."
    )
    expected_issues: list[Annotated[str, Field(min_length=2, max_length=160)]] = Field(
        default_factory=list,
        max_length=20,
        description="Human-defined expected issues used only by evaluation, never by audit agents.",
    )
    privacy_acknowledgement: bool = Field(
        description="Confirms that inputs are sanitized and authorized for analysis."
    )

    @field_validator("privacy_acknowledgement")
    @classmethod
    def acknowledgement_required(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("Privacy acknowledgement is required before an audit can run.")
        return value


class ModelUsage(StrictModel):
    """Provider-reported or approximate usage for one or more calls."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    calls: int = Field(default=0, ge=0)
    estimated_cost_usd: float | None = Field(default=None, ge=0)
    source: str = Field(default="unavailable", description="reported, approximate, mock, or unavailable")

    @model_validator(mode="after")
    def set_total(self) -> ModelUsage:
        expected = self.input_tokens + self.output_tokens
        if self.total_tokens not in {0, expected}:
            raise ValueError("total_tokens must equal input_tokens plus output_tokens")
        self.total_tokens = expected
        return self

    def __add__(self, other: ModelUsage) -> ModelUsage:
        cost = None
        if self.estimated_cost_usd is not None and other.estimated_cost_usd is not None:
            cost = self.estimated_cost_usd + other.estimated_cost_usd
        return ModelUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            calls=self.calls + other.calls,
            estimated_cost_usd=cost,
            source=self.source if self.source == other.source else "mixed",
        )


class EvidenceItem(StrictModel):
    """One directly quoted, source-addressable observation."""

    evidence_id: Annotated[str, Field(pattern=r"^E\d{3}$")]
    source: Literal["website_text", "crm_notes", "lead_process_notes"]
    category: EvidenceCategory
    exact_quote: Annotated[str, Field(min_length=2, max_length=1_000)]
    observation: Annotated[str, Field(min_length=5, max_length=500)]
    confidence: Confidence


class EvidenceCollection(StrictModel):
    """Validated evidence produced by the evidence-specialist agent."""

    items: list[EvidenceItem] = Field(default_factory=list, max_length=30)
    provider_label: str = "unknown"
    mock_generated: bool = False

    @model_validator(mode="after")
    def unique_ids(self) -> EvidenceCollection:
        ids = [item.evidence_id for item in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("Evidence IDs must be unique.")
        return self


class ConversionFinding(StrictModel):
    """A measurable interpretation whose evidence references can be verified."""

    finding_id: Annotated[str, Field(pattern=r"^F\d{3}$")]
    category: EvidenceCategory
    issue: Annotated[str, Field(min_length=8, max_length=500)]
    supporting_evidence_ids: list[Annotated[str, Field(pattern=r"^E\d{3}$")]] = Field(
        default_factory=list, max_length=10
    )
    recommendation: Annotated[str, Field(min_length=8, max_length=800)]
    metric_to_track: Annotated[str, Field(min_length=3, max_length=300)]
    severity: Severity
    confidence: Confidence
    reasoning_summary: Annotated[str, Field(min_length=8, max_length=800)]


class ConversionAnalysis(StrictModel):
    """Bounded set of analyst findings."""

    findings: list[ConversionFinding] = Field(default_factory=list, max_length=25)
    provider_label: str = "unknown"
    mock_generated: bool = False

    @model_validator(mode="after")
    def unique_ids(self) -> ConversionAnalysis:
        ids = [finding.finding_id for finding in self.findings]
        if len(ids) != len(set(ids)):
            raise ValueError("Finding IDs must be unique.")
        return self


class CriticReview(StrictModel):
    """Critic disposition for one analyst finding."""

    finding_id: Annotated[str, Field(pattern=r"^F\d{3}$")]
    status: CriticStatus
    explanation: Annotated[str, Field(min_length=5, max_length=600)]
    missing_evidence: list[Annotated[str, Field(min_length=2, max_length=200)]] = Field(
        default_factory=list, max_length=10
    )
    revised_finding: ConversionFinding | None = None
    critic_confidence: Confidence

    @model_validator(mode="after")
    def revision_matches_status(self) -> CriticReview:
        if self.status == CriticStatus.REVISE and self.revised_finding is None:
            raise ValueError("A revise decision must include revised_finding.")
        if self.revised_finding and self.revised_finding.finding_id != self.finding_id:
            raise ValueError("Revised finding ID must match the reviewed finding.")
        return self


class CriticReviewCollection(StrictModel):
    reviews: list[CriticReview] = Field(default_factory=list, max_length=25)
    provider_label: str = "unknown"
    mock_generated: bool = False


class CriticAgentInput(StrictModel):
    """The critic sees analyst findings plus the evidence needed to verify references."""

    evidence: EvidenceCollection
    analysis: ConversionAnalysis


class ValidatedFinding(ConversionFinding):
    """Approved or successfully revised finding with its critic rationale."""

    critic_status: Literal[CriticStatus.APPROVED, CriticStatus.REVISE]
    critic_explanation: str
    critic_confidence: Confidence


class AuditReport(StrictModel):
    """Complete, review-only result of the specialized workflow."""

    run_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    business_name: str
    industry: Industry
    provider_mode: str
    mock_generated: bool
    evidence: EvidenceCollection
    analyst_findings: ConversionAnalysis
    critic_reviews: CriticReviewCollection
    validated_findings: list[ValidatedFinding]
    rejected_finding_ids: list[str] = Field(default_factory=list)
    human_review_status: HumanReviewStatus = HumanReviewStatus.PENDING
    runtime_seconds: float = Field(ge=0)
    model_usage: ModelUsage
    execution_trace: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    external_actions_performed: bool = False

    @field_validator("external_actions_performed")
    @classmethod
    def no_external_actions(cls, value: bool) -> bool:
        if value:
            raise ValueError("This review-only system cannot perform external business actions.")
        return value


class BaselineAgentOutput(StrictModel):
    """One-call baseline response before report metadata is attached."""

    evidence: EvidenceCollection
    findings: list[ConversionFinding] = Field(default_factory=list, max_length=25)


class BaselineAuditReport(StrictModel):
    """Comparable one-call audit result without specialist or critic stages."""

    run_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    business_name: str
    industry: Industry
    provider_mode: str
    mock_generated: bool
    evidence: EvidenceCollection
    findings: list[ConversionFinding]
    human_review_status: HumanReviewStatus = HumanReviewStatus.PENDING
    runtime_seconds: float = Field(ge=0)
    model_usage: ModelUsage
    execution_trace: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    external_actions_performed: bool = False

    @field_validator("external_actions_performed")
    @classmethod
    def no_external_actions(cls, value: bool) -> bool:
        if value:
            raise ValueError("This review-only system cannot perform external business actions.")
        return value


class EvaluationCase(StrictModel):
    """Synthetic benchmark case with human-defined expectations."""

    case_id: Annotated[str, Field(pattern=r"^[a-z0-9_]+$")]
    description: Annotated[str, Field(min_length=10, max_length=500)]
    business_input: BusinessInput
    expected_issues: list[Annotated[str, Field(min_length=2, max_length=160)]]
    prohibited_claims: list[Annotated[str, Field(min_length=2, max_length=200)]] = Field(
        default_factory=list
    )
    expected_evidence_phrases: list[Annotated[str, Field(min_length=2, max_length=300)]] = Field(
        default_factory=list
    )
    human_acceptance_score: Confidence | None = None


class EvaluationMetrics(StrictModel):
    """Transparent metrics for one workflow on one case."""

    evidence_support_rate: float = Field(ge=0, le=1)
    unsupported_claim_count: int = Field(ge=0)
    expected_issue_recall: float = Field(ge=0, le=1)
    duplicate_finding_count: int = Field(ge=0)
    critic_rejection_count: int = Field(ge=0)
    critic_revision_count: int = Field(ge=0)
    final_finding_count: int = Field(ge=0)
    human_acceptance_score: float = Field(ge=0, le=1)
    human_acceptance_source: Literal["manual", "simulated"]
    runtime_seconds: float = Field(ge=0)
    model_usage: ModelUsage
    estimated_api_cost_usd: float | None = Field(default=None, ge=0)
    actionability_score: float = Field(ge=0, le=1)
    causal_overstatement_count: int = Field(ge=0)


class EvaluationResult(StrictModel):
    """Side-by-side metrics and reports for one benchmark case."""

    case_id: str
    multi_agent_metrics: EvaluationMetrics
    baseline_metrics: EvaluationMetrics
    multi_agent_report: AuditReport
    baseline_report: BaselineAuditReport
    conclusion: str


class AuditRunBundle(StrictModel):
    """Top-level artifact for an interactive or CLI audit."""

    multi_agent_report: AuditReport
    baseline_report: BaselineAuditReport
    comparison: EvaluationResult


class EvaluationSuiteResult(StrictModel):
    """Aggregate evaluation artifact over all synthetic cases."""

    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    mode: str
    case_results: list[EvaluationResult]
    aggregate_table: list[dict[str, str | int | float | None]]
    conclusion: str
