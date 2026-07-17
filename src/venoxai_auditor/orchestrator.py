"""Deterministic, typed orchestration for both audit approaches."""

from __future__ import annotations

import time
from collections.abc import Iterable
from uuid import uuid4

from venoxai_auditor.agents import BaselineAgent, ConversionAgent, CriticAgent, EvidenceAgent
from venoxai_auditor.config import ProviderMode, Settings
from venoxai_auditor.evaluation.metrics import build_evaluation_result
from venoxai_auditor.exceptions import EvidenceValidationError
from venoxai_auditor.providers import AnthropicProvider, MockProvider
from venoxai_auditor.providers.base import ModelProvider
from venoxai_auditor.schemas import (
    AuditReport,
    AuditRunBundle,
    BaselineAuditReport,
    BusinessInput,
    ConversionAnalysis,
    CriticAgentInput,
    CriticReviewCollection,
    CriticStatus,
    EvidenceCollection,
    ModelUsage,
    ValidatedFinding,
)


class AuditOrchestrator:
    """Run explicit stages with bounded outputs and no autonomous loops."""

    def __init__(self, provider: ModelProvider, settings: Settings) -> None:
        self.provider = provider
        self.settings = settings
        self.evidence_agent = EvidenceAgent(provider)
        self.conversion_agent = ConversionAgent(provider)
        self.critic_agent = CriticAgent(provider)
        self.baseline_agent = BaselineAgent(provider)

    @classmethod
    def from_settings(cls, settings: Settings) -> "AuditOrchestrator":
        provider: ModelProvider
        if settings.mode == ProviderMode.MOCK:
            provider = MockProvider(max_findings=settings.max_findings)
        else:
            provider = AnthropicProvider(settings)
        return cls(provider=provider, settings=settings)

    def run(self, business: BusinessInput, case_id: str = "interactive_run") -> AuditRunBundle:
        """Run both fair approaches and calculate a side-by-side comparison."""

        multi = self.run_multi_agent(business)
        baseline = self.run_baseline(business)
        comparison = build_evaluation_result(
            case_id=case_id,
            expected_issues=business.expected_issues,
            human_acceptance_score=None,
            multi_report=multi,
            baseline_report=baseline,
        )
        return AuditRunBundle(
            multi_agent_report=multi,
            baseline_report=baseline,
            comparison=comparison,
        )

    def run_multi_agent(self, business: BusinessInput) -> AuditReport:
        """Run evidence -> analyst -> critic -> validated report in fixed order."""

        start = time.perf_counter()
        run_id = f"multi-{uuid4()}"
        trace = ["input_validated"]
        usage_parts: list[ModelUsage] = []
        agent_input = _without_evaluation_labels(business)

        evidence_result = self.evidence_agent.run(agent_input)
        evidence = evidence_result.output
        usage_parts.append(evidence_result.usage)
        trace.append("evidence_agent")
        validate_evidence_quotes(agent_input, evidence)
        trace.append("evidence_validated")

        analysis_result = self.conversion_agent.run(evidence)
        analysis = _limit_analysis(analysis_result.output, self.settings.max_findings)
        usage_parts.append(analysis_result.usage)
        trace.append("conversion_analyst")

        critic_result = self.critic_agent.run(
            CriticAgentInput(evidence=evidence, analysis=analysis)
        )
        reviews = critic_result.output
        usage_parts.append(critic_result.usage)
        trace.append("critic_agent")
        validated, rejected, errors = apply_critic_decisions(analysis, reviews)
        trace.extend(["critic_decisions_applied", "validated_report_built", "human_review_pending"])

        return AuditReport(
            run_id=run_id,
            business_name=business.business_name,
            industry=business.industry,
            provider_mode=self.provider.label,
            mock_generated=self.provider.is_mock,
            evidence=evidence,
            analyst_findings=analysis,
            critic_reviews=reviews,
            validated_findings=validated,
            rejected_finding_ids=rejected,
            runtime_seconds=time.perf_counter() - start,
            model_usage=_sum_usage(usage_parts),
            execution_trace=trace,
            errors=errors,
        )

    def run_baseline(self, business: BusinessInput) -> BaselineAuditReport:
        """Run the fair single-agent comparator as one logical provider call."""

        start = time.perf_counter()
        agent_input = _without_evaluation_labels(business)
        result = self.baseline_agent.run(agent_input)
        validate_evidence_quotes(agent_input, result.output.evidence)
        findings = result.output.findings[: self.settings.max_findings]
        return BaselineAuditReport(
            run_id=f"baseline-{uuid4()}",
            business_name=business.business_name,
            industry=business.industry,
            provider_mode=self.provider.label,
            mock_generated=self.provider.is_mock,
            evidence=result.output.evidence,
            findings=findings,
            runtime_seconds=time.perf_counter() - start,
            model_usage=result.usage,
            execution_trace=["input_validated", "single_agent_baseline", "human_review_pending"],
        )


def validate_evidence_quotes(business: BusinessInput, evidence: EvidenceCollection) -> None:
    """Reject quotes that do not occur verbatim in their declared source."""

    sources = {
        "website_text": business.website_text,
        "crm_notes": business.crm_notes or "",
        "lead_process_notes": business.lead_process_notes or "",
    }
    invalid = [
        item.evidence_id
        for item in evidence.items
        if item.exact_quote not in sources[item.source]
    ]
    if invalid:
        raise EvidenceValidationError(
            "Evidence quote validation failed for: " + ", ".join(invalid)
        )


def apply_critic_decisions(
    analysis: ConversionAnalysis, reviews: CriticReviewCollection
) -> tuple[list[ValidatedFinding], list[str], list[str]]:
    """Allow only approved or successfully revised findings into the report."""

    by_id = {review.finding_id: review for review in reviews.reviews}
    validated: list[ValidatedFinding] = []
    rejected: list[str] = []
    errors: list[str] = []
    for finding in analysis.findings:
        review = by_id.get(finding.finding_id)
        if review is None:
            rejected.append(finding.finding_id)
            errors.append(f"Critic omitted review for {finding.finding_id}; finding excluded.")
            continue
        if review.status == CriticStatus.REJECTED:
            rejected.append(finding.finding_id)
            continue
        accepted = review.revised_finding if review.status == CriticStatus.REVISE else finding
        if accepted is None:
            rejected.append(finding.finding_id)
            errors.append(f"Critic revision for {finding.finding_id} was empty; finding excluded.")
            continue
        validated.append(
            ValidatedFinding.model_validate(
                {
                    **accepted.model_dump(),
                    "critic_status": review.status,
                    "critic_explanation": review.explanation,
                    "critic_confidence": review.critic_confidence,
                }
            )
        )
    return validated, rejected, errors


def _without_evaluation_labels(business: BusinessInput) -> BusinessInput:
    return business.model_copy(update={"expected_issues": []})


def _limit_analysis(analysis: ConversionAnalysis, maximum: int) -> ConversionAnalysis:
    if len(analysis.findings) <= maximum:
        return analysis
    return analysis.model_copy(update={"findings": analysis.findings[:maximum]})


def _sum_usage(parts: Iterable[ModelUsage]) -> ModelUsage:
    iterator = iter(parts)
    try:
        total = next(iterator)
    except StopIteration:
        return ModelUsage()
    for part in iterator:
        total = total + part
    return total

