# VenoxAI Agentic Lead Conversion Auditor — Technical Summary

## Problem

Small-business conversion audits can sound persuasive while mixing direct observations with assumptions about customer behavior, causality, or revenue. This project makes evidence and review boundaries explicit so recommendations can be inspected before a human acts on them.

## Research question

Does a role-specialized multi-agent workflow produce more grounded, accurate, and actionable small-business conversion audits than a fair single-agent baseline?

## Architecture

The multi-agent path runs in a fixed Python sequence: validated business input → Evidence Agent → verbatim evidence validation → Conversion Analyst → Critic Agent → validated report → pending human review. The comparison path sends the same sanitized input to one capable baseline agent, which extracts evidence and creates findings in one logical call. Both reports enter the same evaluation engine.

No large agent framework is used. Python controls stage order, bounds, retries, run IDs, timestamps, runtimes, and stopping conditions. Pydantic v2 provides strict schemas. Provider logic is injected through a small interface with direct Anthropic SDK and deterministic mock implementations.

## Agent roles

- **Evidence Agent:** preserves exact quotes, sources, categories, observations, and confidence without recommending changes.
- **Conversion Analyst:** receives only validated evidence and creates specific, measurable, evidence-linked findings without causal or revenue claims.
- **Critic Agent:** approves, narrows, or rejects findings that are unsupported, duplicated, vague, exaggerated, unmeasurable, or unrelated.
- **Baseline Agent:** performs the evidence and finding tasks in one call using the same constraints and schemas.

Only approved or successfully revised specialist findings reach the final report. Every report remains pending human review, and the system cannot contact a business or modify an external system.

## Evaluation design

Six synthetic cases cover restaurant, wellness, HVAC, upholstery, professional services, and local retail workflows. Each contains multiple issues, an existing strength, ambiguity, a CRM/follow-up limitation, expected findings, expected evidence phrases, and prohibited claims. Expectations are hidden from agents and used only for scoring.

Metrics include evidence support, unsupported claims, expected-issue recall, duplicate findings, critic decisions, actionability, causal overstatement, runtime, model usage, optional configured cost, and manually supplied or explicitly simulated human acceptance.

## Technologies

Python 3.11+, Anthropic Python SDK, Pydantic v2, Streamlit, pytest, pytest-cov, Ruff, python-dotenv, and standard-library orchestration.

## What currently works

Mock mode runs offline without an API key. The sample CLI audit, six-case evaluation, Streamlit interface, JSON/Markdown exports, and test suite are implemented. The local verification run passed Ruff, all 31 tests, and 88.65% branch-aware coverage. Tests include quote preservation, reference integrity, critic rejection of unsupported and causal findings, duplicate detection, orchestration order, retry bounds, deterministic mock output, CLI execution, export, and privacy safeguards.

The initial mock suite did not establish a multi-agent advantage: both conditions used the same deterministic rules and produced equal support and recall per case. The repository retains that null result.

## Current limitations

The system analyzes supplied text, not page layout, analytics, real user behavior, or live forms. The benchmark is small and synthetic. Mock rules and token-overlap scoring are lexically limited. Human acceptance is simulated unless a reviewer supplies it. The live Anthropic path is implemented and unit-tested with a fake client but requires the reviewer's API key for a paid run.

## Future research

Useful extensions include blinded expert ratings, larger industry-stratified benchmarks, critic/evidence ablations, repeated cross-model trials, calibrated confidence, inter-rater reliability, and cost/latency/quality analysis.

## My contribution

Srithan Gade designed the concept, small-business use case, role architecture, evaluation framework, safety constraints, and presentation goals. The implementation was developed with AI-assisted development tools, then executed, tested, and corrected against explicit acceptance criteria. The work does not claim to have been written without AI assistance.
