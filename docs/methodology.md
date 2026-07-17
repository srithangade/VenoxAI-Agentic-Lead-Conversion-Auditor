# Methodology

## Hypothesis and comparison

The study asks whether separating evidence extraction, analysis, and criticism produces more grounded, accurate, and actionable audits than one capable model call. The software does not encode “multi-agent wins” as an expected outcome. Both paths receive the same sanitized input, use the same provider mode and maximum finding count, and return the same finding schema.

## Multi-agent condition

The evidence role is prohibited from recommending changes or drawing causal conclusions. Its output is checked programmatically for verbatim quote support. The analyst receives only that validated evidence. The critic receives the evidence and findings, then returns a disposition for every finding. Only approvals and complete revisions enter the validated report.

## Baseline condition

The baseline prompt asks one agent to extract evidence and create findings in one logical response. It has the same privacy, grounding, measurement, and causal constraints as the specialist path. It is deliberately not denied information or given a smaller finding budget.

## Synthetic benchmark construction

Six cases cover restaurant, wellness, HVAC, upholstery, professional services, and retail contexts. Each contains:

- multiple plausible conversion issues;
- at least one strong existing practice;
- at least one ambiguous or unmeasured point;
- a CRM or follow-up limitation;
- human-authored expected issues;
- expected direct evidence phrases; and
- prohibited causal or revenue claims.

All company names and narratives are synthetic. Evaluation expectations are removed from provider inputs and used only after both reports exist.

## Structured output reliability

Every agent output is a strict Pydantic model with unknown fields forbidden. Anthropic responses pass through a fence remover, JSON parser, and schema validator. A schema failure triggers one explicit correction request; a second failure becomes a clear `StructuredOutputError`. Mock results are constructed as the same models.

## Human review

Reports start as `Pending review`. The schema also supports `Approved`, `Rejected`, and `Needs revision`, but the application does not assign those decisions automatically. Human acceptance in the evaluation is either manually supplied or labeled `simulated`; the UI and JSON preserve that distinction.

## Reproducibility

Mock mode uses explicit string categories and fixed templates. Given the same input and configuration, it produces the same evidence, findings, and decisions. Run IDs, timestamps, and measured runtimes vary by run and are not treated as content determinism.

## Threats to validity

The suite is small, synthetic, and English-only. Lexical matching can miss paraphrases. A single mock rule set is shared across conditions, which can make outputs identical and reduce the opportunity for a critic advantage to appear. That is acceptable for software verification but insufficient for answering the research question. A credible follow-up study needs blinded expert labels, repeated live-model trials, prespecified statistical tests, confidence intervals, and inter-rater reliability.

