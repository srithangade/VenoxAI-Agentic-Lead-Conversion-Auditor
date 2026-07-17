# Privacy, ethics, and safety

## Data minimization and consent

Version one needs only website copy and optional descriptions of CRM and lead-handling processes. It does not need customer records. Users are warned not to provide names, email addresses, phone numbers, private messages, credentials, secrets, or production CRM exports. `BusinessInput` rejects an audit unless the user explicitly acknowledges that the material is synthetic or authorized.

If a future study uses real business material, the organization should consent to the specific research purpose, retention period, reviewers, and publication plan. Inputs should be de-identified before they enter this system.

## Storage and logging

Inputs are not persisted by default. The CLI writes results only when an output path is supplied, and Streamlit offers user-initiated downloads. Application logic does not log input bodies. The logging helper redacts obvious email addresses, North American phone-number patterns, and Anthropic-style API keys. This pattern matching is defense in depth, not a complete data-loss-prevention system.

## Human review and external actions

Every report starts as `Pending review`. The application cannot send email, contact a business, modify a CRM, schedule an appointment, publish content, or perform another external business action. A qualified person should verify the evidence, relevance, feasibility, privacy impact, and measurement plan before approving a finding.

## Hallucination and omission risk

Structured JSON does not guarantee truth. A model can quote the wrong passage, misunderstand a workflow, miss an important issue, produce a misleading metric, or overstate confidence. Verbatim quote checks reduce invented evidence but do not establish that the analyst's interpretation is correct. The critic can also fail.

## Causality and commercial claims

Website text and process notes cannot show that a design issue caused lost leads or revenue. The prompts prohibit causal and financial impact claims, the mock critic flags explicit causal language, and the metrics count causal overstatements. These controls do not replace experimental or observational evidence.

VenoxAI may have a commercial interest in conversion consulting or implementation. That conflict should be disclosed to any evaluated business or research participant. Recommendations should not be used to manufacture urgency or imply that VenoxAI's services are the only solution.

## Independent validation

Operational decisions require independent checks using analytics, usability testing, accessibility review, process observation, and domain expertise. Research conclusions require blinded human ratings, a larger benchmark, repeated trials, uncertainty reporting, and peer review. This repository is a prototype for studying an architecture, not a validated diagnostic instrument.

