# Two-minute demo script

**0:00–0:20 — Business problem**

“Small businesses often receive conversion advice that sounds confident but is difficult to verify. My project tests a more auditable approach: every recommendation must trace back to supplied website or process evidence, and a human remains responsible for the final decision.”

**0:20–0:40 — Why specialized agents**

“The multi-agent workflow separates three jobs that can conflict. The Evidence Agent can only extract facts. The Conversion Analyst can interpret those facts and propose measurable actions. The Critic independently checks support, duplication, exaggeration, causality, and actionability. Plain Python controls the sequence, so there is no hidden autonomous loop.”

**0:40–1:00 — Evidence preservation**

“I’ll run the synthetic restaurant case in offline mock mode. Each evidence item has an ID, source, category, exact quote, observation, and confidence. The orchestrator then verifies that the quote occurs verbatim in the declared source. An invented quote causes the run to fail instead of being silently accepted.”

**1:00–1:20 — Critic behavior**

“Analyst findings must cite those evidence IDs and name a metric. The critic can approve, revise, or reject. The test suite shows it rejecting a nonexistent evidence reference, an unsupported claim that a process causes lost revenue, and a duplicate. Only approvals and complete revisions appear in the validated report.”

**1:20–1:40 — Baseline comparison**

“The same input also goes to a single capable baseline agent, which does evidence extraction and analysis in one call. The evaluation compares evidence support, issue recall, duplicates, actionability, causal overstatement, runtime, and usage. The baseline is not intentionally weakened.”

**1:40–1:52 — Current result and limitations**

“In the initial six-case mock benchmark, both approaches had equal support and recall, so the software correctly says the data do not establish a multi-agent advantage. The cases are synthetic, the mock rules are lexical, and website text cannot prove causality or revenue impact.”

**1:52–2:00 — Research extensions**

“The next study would use blinded expert ratings, more cases, repeated live-model trials, critic ablations, and confidence intervals. The repository is a reproducible starting point for that research—not a claim that the question is already answered.”

