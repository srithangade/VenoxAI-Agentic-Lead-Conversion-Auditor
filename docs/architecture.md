# Architecture

## Design goals

The system makes role specialization, evidence flow, and failure handling visible in ordinary Python. It intentionally avoids LangChain, LangGraph, CrewAI, AutoGen, and similar frameworks so a reviewer can trace every stage.

```mermaid
flowchart TD
    BI["Business Input\nPydantic validation + privacy acknowledgement"]
    BI --> EA["Evidence Agent"]
    EA --> EV["Verbatim quote validation"]
    EV --> CA["Conversion Analyst"]
    CA --> CR["Critic Agent"]
    CR -->|approved or revised| VF["Validated findings"]
    CR -->|rejected| RF["Excluded findings"]
    VF --> AR["Audit Report\nPending review"]

    BI --> BA["Single-Agent Baseline\none logical call"]
    BA --> BR["Baseline Report\nPending review"]

    AR --> ME["Metric engine"]
    BR --> ME
    EC["EvaluationCase expectations"] --> ME
    ME --> ER["Side-by-side EvaluationResult"]
```

## Boundaries

`BusinessInput` validates the consent flag, text lengths, industry, and optional notes. Before either provider receives an evaluation case, `expected_issues` is removed to prevent benchmark-label leakage.

`EvidenceAgent` accepts `BusinessInput` and returns `EvidenceCollection`. The orchestrator verifies that each `exact_quote` occurs in the declared `website_text`, `crm_notes`, or `lead_process_notes` source.

`ConversionAgent` accepts only `EvidenceCollection`. It cannot see the business name, raw notes beyond extracted quotes, or expected issues. `CriticAgent` receives a typed `CriticAgentInput` containing the evidence and analyst output needed to verify references.

`BaselineAgent` accepts the same label-free `BusinessInput` and returns `BaselineAgentOutput` containing evidence plus comparable `ConversionFinding` objects in one logical call.

## Provider abstraction

`ModelProvider.generate()` accepts an agent name, role prompt, typed payload, and output model. It returns a validated model plus `ModelUsage`.

- `MockProvider` is deterministic, offline, and rule-based. It records call order for tests and labels every result as mock-generated.
- `AnthropicProvider` uses the official SDK, temperature zero, an injected JSON Schema, bounded transport/API retries, and one correction request after a parse or schema failure. It reports provider token usage when available. API keys are read only from the environment.

## Control flow and stopping

The orchestrator performs one call per specialist stage and one baseline call. There are no autonomous loops. `VENOXAI_MAX_FINDINGS` bounds both outputs. The SDK retry count is limited to zero through five, and the structured-output correction is attempted once. Missing critic reviews fail closed: the affected finding is excluded and an error is recorded.

## State and artifacts

Shared state is represented by typed stage results passed through the orchestrator, not a hidden global agent memory. Reports contain run IDs, UTC timestamps, provider labels, runtimes, usage, execution traces, errors, and a `Pending review` status. Persistence occurs only when a CLI output path is supplied or a Streamlit download is requested.
