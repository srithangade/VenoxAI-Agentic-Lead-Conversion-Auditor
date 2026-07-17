"""Streamlit research demo for the VenoxAI audit comparison."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from venoxai_auditor.config import Settings  # noqa: E402
from venoxai_auditor.evaluation.evaluator import (  # noqa: E402
    load_cases,
    run_evaluation_suite,
)
from venoxai_auditor.orchestrator import AuditOrchestrator  # noqa: E402
from venoxai_auditor.report_builder import report_to_markdown  # noqa: E402
from venoxai_auditor.schemas import BusinessInput, Industry  # noqa: E402

st.set_page_config(
    page_title="VenoxAI Agentic Lead Conversion Auditor",
    page_icon="🧭",
    layout="wide",
)
st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2rem;}
    [data-testid="stMetric"] {border: 1px solid #dbe4ea; border-radius: 12px; padding: 14px;}
    .research-note {background: #f2f7f8; border-left: 4px solid #167b83; padding: 1rem; border-radius: 6px;}
    </style>
    """,
    unsafe_allow_html=True,
)

PAGES = [
    "Project Overview",
    "Run Audit",
    "Multi-Agent Results",
    "Single-Agent Baseline",
    "Comparison",
    "Evaluation Suite",
    "Architecture and Methodology",
    "Limitations and Ethics",
]


def main() -> None:
    """Render one section at a time while retaining local session results."""

    with st.sidebar:
        st.title("VenoxAI Auditor")
        page = st.radio("Research demo", PAGES)
        st.caption("Offline mock mode is deterministic and selected by default.")
    if page == "Project Overview":
        overview()
    elif page == "Run Audit":
        run_audit_page()
    elif page == "Multi-Agent Results":
        multi_results()
    elif page == "Single-Agent Baseline":
        baseline_results()
    elif page == "Comparison":
        comparison_page()
    elif page == "Evaluation Suite":
        evaluation_page()
    elif page == "Architecture and Methodology":
        architecture_page()
    else:
        ethics_page()


def overview() -> None:
    st.title("VenoxAI Agentic Lead Conversion Auditor")
    st.subheader("Evidence-grounded conversion audits, tested against a fair baseline")
    st.markdown(
        '<div class="research-note"><strong>Research question:</strong> Does a role-specialized '
        "multi-agent workflow produce more grounded, accurate, and actionable small-business "
        "conversion audits than a single-agent baseline?</div>",
        unsafe_allow_html=True,
    )
    st.write(
        "This research prototype separates evidence extraction, conversion analysis, and criticism, "
        "then compares the validated output with a one-call baseline using transparent metrics."
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Specialized roles", "3")
    c2.metric("Synthetic cases", "6")
    c3.metric("External actions", "0")
    st.info("No live website scraping, email, CRM modification, publishing, or customer contact occurs.")


def run_audit_page() -> None:
    st.title("Run Audit")
    st.warning(
        "Use only synthetic or consented text. Do not enter customer names, email addresses, phone "
        "numbers, private CRM records, credentials, or secrets. Inputs are not persisted by default."
    )
    sample_names = ["Custom input"] + [path.stem for path in sorted((ROOT / "examples").glob("*.json"))]
    selected_sample = st.selectbox("Starting point", sample_names)
    sample = _sample_payload(selected_sample)
    with st.form("audit_form"):
        business_name = st.text_input("Business name", value=sample.get("business_name", "Synthetic Demo Business"))
        industries = [item.value for item in Industry]
        default_industry = sample.get("industry", Industry.OTHER.value)
        industry = st.selectbox(
            "Industry", industries, index=industries.index(default_industry) if default_industry in industries else -1
        )
        website_text = st.text_area(
            "Website text", value=sample.get("website_text", ""), height=220
        )
        crm_notes = st.text_area("Optional sanitized CRM notes", value=sample.get("crm_notes", ""))
        lead_notes = st.text_area(
            "Optional sanitized lead-process notes", value=sample.get("lead_process_notes", "")
        )
        mode = st.selectbox("Provider mode", ["mock", "anthropic"])
        acknowledgement = st.checkbox(
            "I confirm this input is synthetic or authorized and contains no private customer records."
        )
        submitted = st.form_submit_button("Run both audit approaches", type="primary")
    if submitted:
        try:
            business = BusinessInput(
                business_name=business_name,
                industry=Industry(industry),
                website_text=website_text,
                crm_notes=crm_notes or None,
                lead_process_notes=lead_notes or None,
                privacy_acknowledgement=acknowledgement,
            )
            progress = st.progress(5, text="Validating input")
            progress.progress(20, text="Running evidence, analyst, and critic roles")
            bundle = AuditOrchestrator.from_settings(Settings.from_env(mode)).run(business)
            progress.progress(85, text="Running single-agent baseline and comparison")
            st.session_state.audit_bundle = bundle
            progress.progress(100, text="Audit ready for human review")
            st.success("Audit complete. Open the result sections in the sidebar.")
            _download_buttons(bundle)
        except Exception as exc:  # Streamlit must present schema/provider errors without a traceback.
            st.error(f"Audit could not be completed: {exc}")


def multi_results() -> None:
    st.title("Multi-Agent Results")
    bundle = _bundle_or_notice()
    if bundle is None:
        return
    report = bundle.multi_agent_report
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Evidence", len(report.evidence.items))
    c2.metric("Analyst findings", len(report.analyst_findings.findings))
    c3.metric("Validated", len(report.validated_findings))
    c4.metric("Rejected", len(report.rejected_finding_ids))
    st.subheader("Extracted evidence")
    st.dataframe([item.model_dump(mode="json") for item in report.evidence.items], use_container_width=True)
    st.subheader("Critic decisions")
    st.dataframe(
        [review.model_dump(mode="json", exclude={"revised_finding"}) for review in report.critic_reviews.reviews],
        use_container_width=True,
    )
    st.subheader("Approved and revised findings")
    st.dataframe([item.model_dump(mode="json") for item in report.validated_findings], use_container_width=True)
    st.caption(
        f"Human-review status: {report.human_review_status.value} · Runtime: {report.runtime_seconds:.4f}s · "
        f"Estimated tokens: {report.model_usage.total_tokens}"
    )
    _download_buttons(bundle)


def baseline_results() -> None:
    st.title("Single-Agent Baseline")
    bundle = _bundle_or_notice()
    if bundle is None:
        return
    report = bundle.baseline_report
    st.write(
        "The baseline receives the same sanitized business input and produces evidence plus comparable "
        "findings in one logical model call. It is not intentionally weakened."
    )
    st.dataframe([item.model_dump(mode="json") for item in report.findings], use_container_width=True)
    st.caption(
        f"Human-review status: {report.human_review_status.value} · Runtime: {report.runtime_seconds:.4f}s · "
        f"Estimated tokens: {report.model_usage.total_tokens}"
    )


def comparison_page() -> None:
    st.title("Comparison")
    bundle = _bundle_or_notice()
    if bundle is None:
        return
    result = bundle.comparison
    rows = []
    for label, metrics in (
        ("Multi-agent", result.multi_agent_metrics),
        ("Single-agent", result.baseline_metrics),
    ):
        row = {"approach": label, **metrics.model_dump(mode="json", exclude={"model_usage"})}
        row["estimated_tokens"] = metrics.model_usage.total_tokens
        rows.append(row)
    st.dataframe(rows, use_container_width=True)
    st.info(result.conclusion)
    st.caption("Human acceptance is simulated unless a human score is explicitly supplied in a benchmark case.")
    _download_buttons(bundle)


def evaluation_page() -> None:
    st.title("Evaluation Suite")
    st.write("Six sanitized synthetic cases cover restaurant, wellness, HVAC, upholstery, professional services, and retail.")
    mode = st.selectbox("Suite provider mode", ["mock", "anthropic"], key="suite_mode")
    if st.button("Run evaluation suite", type="primary"):
        try:
            with st.spinner("Running both approaches across six cases…"):
                cases = load_cases(ROOT / "examples")
                suite = run_evaluation_suite(
                    AuditOrchestrator.from_settings(Settings.from_env(mode)), cases
                )
                st.session_state.evaluation_suite = suite
        except Exception as exc:
            st.error(f"Evaluation could not be completed: {exc}")
    suite = st.session_state.get("evaluation_suite")
    if suite:
        st.dataframe(suite.aggregate_table, use_container_width=True)
        st.info(suite.conclusion)
        st.download_button(
            "Download evaluation JSON",
            suite.model_dump_json(indent=2),
            file_name="venoxai_evaluation.json",
            mime="application/json",
        )


def architecture_page() -> None:
    st.title("Architecture and Methodology")
    st.code(
        "Business Input → Evidence Agent → Evidence Validation → Conversion Analyst → Critic Agent\n"
        "              → Validated Report → Human Review\n\n"
        "Business Input → Single-Agent Baseline → Baseline Report\n\n"
        "Both reports → Evaluation Engine → Comparison Metrics",
        language="text",
    )
    st.markdown(
        """
        - Deterministic Python controls order, bounds, IDs, validation, and stopping conditions.
        - Pydantic v2 rejects malformed structured outputs.
        - Evidence quotes are checked verbatim against their declared input source.
        - The critic is a quality gate; only approved or successfully revised findings reach the report.
        - Mock mode uses explicit rules. Anthropic mode uses the official SDK with bounded retries.
        - The evaluation uses token-overlap and rule-based metrics, not a hidden model grader.
        """
    )


def ethics_page() -> None:
    st.title("Limitations and Ethics")
    st.markdown(
        """
        This prototype analyzes supplied text, not real user behavior. Website copy cannot establish causality,
        revenue impact, accessibility compliance, or actual conversion rates. Mock rules are deterministic but
        lexically limited; model outputs can still be wrong. Synthetic evaluation cases do not demonstrate
        general superiority.

        Use requires data minimization, client consent, human review, independent validation, and disclosure
        that VenoxAI has a commercial interest in lead-conversion services. The system never contacts a business,
        modifies a CRM, sends email, publishes a report, or takes another external action.
        """
    )


def _sample_payload(name: str) -> dict:
    if name == "Custom input":
        return {}
    raw = json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))
    return raw["business_input"]


def _bundle_or_notice():
    bundle = st.session_state.get("audit_bundle")
    if bundle is None:
        st.info("Run an audit first. Results remain only in this Streamlit session unless downloaded.")
    return bundle


def _download_buttons(bundle) -> None:
    col1, col2, col3 = st.columns(3)
    col1.download_button(
        "Final report JSON",
        bundle.multi_agent_report.model_dump_json(indent=2),
        file_name="validated_audit_report.json",
        mime="application/json",
    )
    col2.download_button(
        "Comparison JSON",
        bundle.comparison.model_dump_json(indent=2),
        file_name="audit_comparison.json",
        mime="application/json",
    )
    col3.download_button(
        "Human-readable Markdown",
        report_to_markdown(bundle.multi_agent_report),
        file_name="validated_audit_report.md",
        mime="text/markdown",
    )


if __name__ == "__main__":
    main()

