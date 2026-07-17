"""Human-readable and machine-readable, opt-in report exports."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel

from venoxai_auditor.schemas import AuditReport, AuditRunBundle


def report_to_markdown(report: AuditReport) -> str:
    """Render a concise audit for human review without performing external actions."""

    lines = [
        f"# Lead Conversion Audit: {report.business_name}",
        "",
        f"- Run ID: `{report.run_id}`",
        f"- Industry: {report.industry.value}",
        f"- Provider: {report.provider_mode}",
        f"- Mock-generated: {'yes' if report.mock_generated else 'no'}",
        f"- Human-review status: **{report.human_review_status.value}**",
        f"- External actions performed: **{str(report.external_actions_performed).lower()}**",
        "",
        "## Validated findings",
        "",
    ]
    if not report.validated_findings:
        lines.append("No findings passed the critic gate.")
    for finding in report.validated_findings:
        lines.extend(
            [
                f"### {finding.finding_id}: {finding.category.value}",
                "",
                f"- Issue: {finding.issue}",
                f"- Evidence: {', '.join(finding.supporting_evidence_ids)}",
                f"- Recommendation: {finding.recommendation}",
                f"- Metric: {finding.metric_to_track}",
                f"- Severity / confidence: {finding.severity.value} / {finding.confidence:.2f}",
                f"- Critic decision: {finding.critic_status.value} — {finding.critic_explanation}",
                "",
            ]
        )
    lines.extend(["## Evidence", ""])
    for item in report.evidence.items:
        lines.extend(
            [
                f"- **{item.evidence_id}** ({item.source}, {item.category.value}): "
                f'“{item.exact_quote}”',
                f"  - Observation: {item.observation} (confidence {item.confidence:.2f})",
            ]
        )
    lines.extend(
        [
            "",
            "## Review notice",
            "",
            "This synthetic decision-support output is not published or acted upon automatically. "
            "A human must approve, reject, or request revision.",
        ]
    )
    return "\n".join(lines) + "\n"


def save_model_json(model: BaseModel, path: str | Path) -> Path:
    """Save a result only when a caller explicitly requests persistence."""

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(model.model_dump_json(indent=2), encoding="utf-8")
    return destination


def save_bundle(bundle: AuditRunBundle, json_path: str | Path, markdown_path: str | Path) -> None:
    """Save both reproducible JSON and the human-readable validated report."""

    save_model_json(bundle, json_path)
    destination = Path(markdown_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(report_to_markdown(bundle.multi_agent_report), encoding="utf-8")

