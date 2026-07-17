# VenoxAI Agentic Lead Conversion Auditor

> A reproducible Python research prototype that compares an evidence-gated, role-specialized lead-conversion audit with a fair single-agent baseline.

**Author:** Srithan Gade — Junior at Lenape High School; Founder of VenoxAI

## Research question

Does a role-specialized multi-agent workflow produce more grounded, accurate, and actionable small-business conversion audits than a single-agent baseline?

This repository is designed as research software, not an autonomous sales product. It accepts website copy and optional sanitized process notes, preserves directly quoted evidence, proposes measurable conversion improvements, subjects every multi-agent finding to a critic, and leaves the result in **Pending review**. It never sends email, changes a CRM, contacts a business, scrapes a live website, or publishes a report.

## Why this matters

Small-business conversion advice often mixes observation, inference, and confident-sounding speculation. This project makes those boundaries inspectable. Evidence has source-addressable IDs; findings must reference those IDs; a critic can approve, revise, or reject each finding; and a transparent evaluation harness compares the resulting report with a capable one-call baseline. The design makes it possible to test agent specialization rather than assuming it helps.

## System architecture

```mermaid
flowchart LR
    BI["Business Input"] --> EA["Evidence Agent"]
    EA --> EV["Evidence Validation"]
    EV --> CA["Conversion Analyst"]
    CA --> CR["Critic Agent"]
    CR --> VR["Validated Report"]
    VR --> HR["Human Review"]

    BI --> SA["Single-Agent Baseline"]
    SA --> BR["Baseline Report"]

    VR --> EE["Evaluation Engine"]
    BR --> EE
    EE --> CM["Comparison Metrics"]
```

Deterministic Python—not an agent framework—controls the stage order, maximum findings, retry counts, validation, stopping conditions, run IDs, timestamps, and runtime tracking.

### Multi-agent workflow

1. **Evidence Agent:** extracts only directly supported observations, exact quotes, sources, categories, and confidence scores.
2. **Evidence validation:** rejects any quote that does not occur verbatim in its declared input source.
3. **Conversion Analyst:** receives only validated evidence and creates evidence-linked issues, recommendations, metrics, severity, confidence, and concise reasoning summaries.
4. **Critic Agent:** approves, revises, or rejects every finding. Unsupported, duplicated, causal, vague, unmeasurable, or irrelevant findings do not pass unchanged.
5. **Validated report:** includes only approved or successfully revised findings and remains pending human review.

### Single-agent baseline

The baseline receives the same sanitized business input and performs evidence extraction plus recommendation generation in one logical provider call. It returns the same evidence and finding schemas used by the multi-agent path. The prompt explicitly says not to weaken the baseline, which supports a fairer comparison.

## What currently works

- Python 3.11+ package with Pydantic v2 contracts and dependency injection
- Direct Anthropic SDK provider with bounded API retries, one structured-output correction attempt, safe errors, and usage tracking
- Deterministic offline mock provider requiring no key or network
- Evidence, analyst, critic, and baseline roles in separate modules
- Exact quote validation and critic-gated final reports
- JSON and Markdown exports only when explicitly requested
- Streamlit application with all eight requested research sections and download controls
- CLI sample audits and six-case evaluation runner
- Six realistic, sanitized synthetic cases
- Rule-based support, recall, duplicate, actionability, causal-overstatement, runtime, usage, cost, and acceptance metrics
- 31 offline tests covering schemas, agents, critic safety, orchestration order, retries, metrics, CLI execution, exports, and privacy guardrails

## Quick start

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -e ".[dev]"
& ".\.venv\Scripts\python.exe" run_audit.py --sample restaurant --mode mock
```

These commands do not activate the environment, so they work even when PowerShell script execution is disabled. Python 3.12 or 3.13 also satisfies the package requirement.

### macOS or Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev]'
python run_audit.py --sample restaurant --mode mock
```

## Mock mode

Mock mode is the default. It uses fixed lexical rules, stable IDs, and synthetic fixtures, so reviewers can run the application, tests, and evaluation without credentials or network access.

```powershell
& ".\.venv\Scripts\python.exe" run_audit.py --sample hvac_company --mode mock
& ".\.venv\Scripts\python.exe" run_audit.py --input examples/upholstery_business.json --mode mock
& ".\.venv\Scripts\python.exe" run_audit.py --sample restaurant --mode mock `
  --output results/restaurant_audit.json `
  --markdown results/restaurant_report.md
& ".\.venv\Scripts\python.exe" run_evaluation.py --mode mock --output results/evaluation.json
```

Installed console scripts are also available:

```powershell
& ".\.venv\Scripts\venoxai-audit.exe" --sample restaurant --mode mock
& ".\.venv\Scripts\venoxai-evaluate.exe" --mode mock
```

## Anthropic API mode

Copy `.env.example` to `.env`, provide your own key, and set an Anthropic model ID available to your account:

```dotenv
VENOXAI_MODE=anthropic
ANTHROPIC_API_KEY=your_key_here
ANTHROPIC_MODEL=your_model_id_here
```

Then run:

```powershell
& ".\.venv\Scripts\python.exe" run_audit.py --sample restaurant --mode anthropic
```

The key is read from the environment, never printed, and never stored in source. API errors and timeouts are retried only within the configured bound. Estimated cost remains `null` unless both per-million-token rates are explicitly configured; the project does not hardcode pricing claims. The Anthropic path is implemented and unit-tested with a fake client, but no live paid call is included in the checked-in results.

## Streamlit application

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
```

The interface contains Project Overview, Run Audit, Multi-Agent Results, Single-Agent Baseline, Comparison, Evaluation Suite, Architecture and Methodology, and Limitations and Ethics sections. Inputs remain in the Streamlit session unless the user explicitly downloads an artifact.

## Example verified mock output

The repository's restaurant sample produced:

```text
Audit completed for Cedar Table Test Kitchen
Mode: mock-rules-v1 (mock-generated: True)
Multi-agent: 9 evidence items, 3 validated findings, 0 rejected
Single-agent baseline: 3 findings
Human-review status: Pending review
The measured metrics do not establish a multi-agent advantage for this case.
```

The six-case mock suite likewise did **not** establish that the multi-agent workflow is better than the baseline. Equal deterministic rules produced equal support and recall in this initial benchmark. That null result is retained rather than rewritten as a success claim.

## Evaluation methodology

The suite covers restaurant, wellness, HVAC, upholstery, professional services, and local retail scenarios. Each case includes multiple conversion issues, one existing strength, an ambiguous point, a process/CRM limitation, human-defined expected issues, exact evidence phrases, and prohibited unsupported claims.

Metrics are calculated without a hidden model grader:

| Metric | Operational definition |
|---|---|
| Evidence support rate | Findings with at least one reference and no reference outside the report evidence |
| Unsupported claim count | Findings failing the support test |
| Expected issue recall | Expected issues matched to finding text by documented token overlap |
| Duplicate finding count | Later issues with Jaccard similarity at or above 0.70 |
| Critic rejection/revision count | Multi-agent critic decisions; zero for the baseline |
| Human acceptance | Manually supplied when present; otherwise clearly labeled simulated |
| Actionability | Average presence of a specific issue, recommendation, metric, and valid evidence |
| Causal overstatement | Explicit rule match for unjustified causal or revenue language |
| Usage and cost | Provider usage where available; cost only with user-configured rates |

See [docs/methodology.md](docs/methodology.md) and [docs/evaluation.md](docs/evaluation.md) for formulas, fairness constraints, and validity threats.

## Tests and quality checks

```powershell
& ".\.venv\Scripts\python.exe" -m ruff check .
& ".\.venv\Scripts\python.exe" -m pytest
& ".\.venv\Scripts\python.exe" -m pytest --cov=venoxai_auditor --cov-report=term-missing --cov-fail-under=80
```

Verified locally on Python 3.13.4:

- Ruff: passed
- pytest: **31 passed**
- branch-aware coverage: **88.65%**
- mock sample CLI: passed
- six-case mock evaluation CLI: passed
- Streamlit headless startup: see the verification notes in the final repository handoff

## Repository structure

```text
venoxai-agentic-lead-auditor/
├── app.py                         # Streamlit research interface
├── run_audit.py                   # Repository-local audit CLI
├── run_evaluation.py              # Repository-local suite CLI
├── examples/                      # Six synthetic EvaluationCase files
├── docs/                          # Architecture, methods, ethics, demo, portfolio brief
├── results/                       # Opt-in sample artifacts
├── src/venoxai_auditor/
│   ├── agents/                    # Four explicit role adapters
│   ├── prompts/                   # Separate role/privacy instructions
│   ├── providers/                 # Anthropic and deterministic mock providers
│   ├── evaluation/                # Matching, metrics, and suite runner
│   ├── schemas.py                 # Pydantic v2 contracts
│   ├── orchestrator.py            # Fixed control flow and critic gate
│   ├── report_builder.py          # Opt-in JSON/Markdown export
│   └── cli.py                     # Installed entry points
└── tests/                         # Offline unit and end-to-end tests
```

## Screenshot placeholder

![Streamlit interface screenshot placeholder](docs/images/streamlit-placeholder.svg)

The placeholder avoids presenting a fabricated UI capture. A real screenshot can be added after a reviewer runs the local Streamlit application.

## Ethical and privacy considerations

- Use synthetic data or obtain client consent before analysis.
- Do not enter customer names, email addresses, phone numbers, private CRM exports, credentials, or secrets.
- Inputs are not persisted by default; log filters redact obvious emails, phone numbers, and Anthropic-style keys.
- A human must review every recommendation. No business action is automated.
- Website text alone cannot establish causality, accessibility compliance, financial impact, or customer behavior.
- AI and rules can omit issues, misread ambiguity, or produce misleading recommendations.
- VenoxAI's commercial interest in conversion services should be disclosed to evaluated organizations.
- Independent validation with behavioral data and domain experts is required before operational use.

See [docs/ethics.md](docs/ethics.md) for the complete treatment.

## Known limitations

- Version one analyzes supplied text only and does not inspect layouts, forms, analytics, page performance, or live sites.
- Mock mode is lexically limited and is intended for reproducibility, not language understanding.
- Expected-issue matching is transparent token overlap, not semantic expert judgment.
- The synthetic suite is small and cannot support broad claims of generalization.
- Human acceptance is simulated unless a benchmark author supplies a manual score.
- Runtime in mock mode is not representative of live model latency.
- The live Anthropic path requires the reviewer's key and was not exercised for the checked-in sample artifacts.

## Future research directions

- Preregistered, blinded expert scoring of groundedness and actionability
- Larger benchmark sets with industry-stratified confidence intervals
- Inter-rater reliability for expected issues and human acceptance
- Ablations that remove the critic or evidence specialist separately
- Prompt/model sensitivity and retry/failure analysis
- Calibrated evidence entailment tests and contradiction detection
- Consented analytics inputs for observational validation without causal overclaiming
- Cost/latency/quality Pareto analysis across providers and model sizes

## Author contribution statement

Srithan Gade designed the project concept, small-business use case, agent-role structure, evaluation framework, safety requirements, and presentation goals. The implementation was developed with AI-assisted development tools and then executed, tested, reviewed, and corrected against the stated acceptance criteria. This repository does not claim that the code was produced without AI assistance, and it does not exaggerate the maturity or research results of the prototype.

## License

[MIT](LICENSE)
