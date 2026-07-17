# Evaluation

## Cases

| Case | Primary workflow risks | Existing strength |
|---|---|---|
| Restaurant | Offline booking, voicemail delay, no confirmation, spreadsheet tracking | Visible diner reviews |
| Wellness center | Staff-mediated booking, mobile barrier, manual reminders, response delay | Practitioner credentials |
| HVAC company | Unstructured quote intake, missed calls, untracked pipeline | License and insurance information |
| Upholstery business | Channel switching, generic CTA, manual quote tracking | Dated project gallery |
| Professional services | Unclear consultation CTA, no booking, incomplete CRM ownership | Verified adviser credentials |
| Local retail | Phone-only stock inquiry, mobile form barrier, unassigned requests | Detailed product education |

## Metric definitions

Let `F` be final findings and `E` the set of evidence IDs in that approach's report.

- **Evidence support rate:** number of findings with one or more evidence IDs and every ID in `E`, divided by `|F|`. The empty-set convention is 1.0 because there are no unsupported findings.
- **Unsupported claim count:** findings that fail the preceding support test.
- **Expected issue recall:** human expected issues matched by token containment overlap of at least 0.50 with category, issue, and recommendation text.
- **Duplicate count:** later findings whose issue has Jaccard token similarity of at least 0.70 with an earlier issue.
- **Critic rejection/revision counts:** dispositions in the multi-agent review collection; zero by design for the baseline.
- **Actionability:** average of four binary checks per finding: issue length, recommendation length, metric length, and valid evidence support.
- **Causal overstatement:** count of findings matching a documented causal/revenue phrase pattern.
- **Human acceptance:** manually supplied `[0,1]` score when available; otherwise a clearly labeled simulation combining support, actionability, and a causal penalty.
- **Usage:** provider-reported or mock-estimated input/output tokens.
- **Estimated cost:** `null` unless the operator explicitly supplies both input and output prices per million tokens.

## Verified initial mock run

All six cases completed in deterministic mock mode. Both approaches had an evidence support rate of 1.00 for every case and identical expected-issue recall within each case. Recall ranged from 0.50 to 1.00 under the simple lexical matcher. The suite conclusion was:

> Across this synthetic suite, the measured support and recall metrics do not establish that the multi-agent workflow is better than the single-agent baseline.

This is a software and methodology baseline, not a positive empirical result. The multi-agent condition performs more role calls and therefore has a higher runtime and estimated token count in mock mode. Live model latency and usage may differ.

## Proposed stronger study

1. Freeze prompts and preregister metrics and exclusion criteria.
2. Expand to a balanced synthetic and consented corpus.
3. Run repeated trials across model families and temperatures.
4. Blind multiple domain reviewers to the condition.
5. Record groundedness, issue recall, actionability, severity calibration, and reviewer acceptance.
6. Report confidence intervals, inter-rater agreement, cost, latency, and failure rates.
7. Add ablations for evidence-only and critic-only contributions.

