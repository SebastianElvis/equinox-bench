Follow-up to your review of the TLA-AgentBench paper design. I accepted your three factual corrections and fixed two of them in code:

- OFFICIAL_TOKEN_LIMIT was 20,000,000 while docs/HARNESS.md:176 names 250,000 the official accounting limit. Now 250,000. You were right that this had to be frozen before spending.
- Two CLI dispatch bugs (diagnose-task-candidate read args.wrapper, evaluate-task-semantics read args.candidate) would have made every semantic slot record an orchestration_error inside the container. Fixed with regression tests.
- Confirmed: the 6 evaluator-complete tasks all have semantic_validation: unknown and are disjoint from the 20 semantically validated tasks.

Now I need your agreement on scope. You said minimum 30 Tier-1 tasks, at least 20 non-canonical. Here is the measured cost of getting there, from a repo audit:

- Hidden checks are 0% mechanically generable. Check.tla is roughly 60 lines of per-task protocol semantics and it gates the .cfg files, which gate checks.yaml.
- Traces are 60-70% mechanical, mutants roughly 30% mechanical.
- None of the 20 candidate tasks has a golden spec. Authoring it is step 0 and is human.
- Each new evaluator package needs roughly 90-130 TLC invocations plus about one expert-day.
- Therefore 6 -> 30 is roughly 24 expert-days on one machine.

I also have assets you did not know about:
- examples/submissions/ contains independently written submissions for all 6 Tier-1 tasks (3 labelled "golden", 3 labelled "direct"). Scoring these through the full gate stack measures the evaluator's false-reject rate on expert solutions, which is exactly the construct-validity test you demanded in your answer 7 and your rejection criterion in answer 5. This costs no money and I can run it today.
- Each Tier-1 package already retains 12-14 semantic mutants with audited distinguishing traces. That is a measured false-accept rate against deliberately flawed solutions.

THE FORK. Choose one and defend it, or propose a better fourth option.

Option A. Reframe the paper as "artifact-first construction method + behavioral evaluator + 6-task pilot". Zero extra curation. Ships now. Your answer 1 says this is not a benchmark comparison paper.

Option B. Grow Tier 1 to about 30 using LLM agents to author the evaluator packages (hidden checks derived from upstream invariants, mutants generated mechanically, traces from the projected basis), with human review. Roughly 2-4 days of wall clock with parallel agents and serialized TLC. Concern: the evaluator artifacts would be authored by the same model families we evaluate. The repo already forbids model-authored UPSTREAM sources (admission rule 13) precisely to avoid circular evaluation.

Option C. Grow Tier 1 to about 15, prioritizing non-canonical and industrial sources only, and keep the 6 canonical ones as a declared contaminated development anchor that is reported separately and excluded from the headline.

SPECIFIC QUESTIONS:

1. Which option, and why? If B, does LLM-authored evaluator machinery create a circularity that a reviewer would reject, given that the golden transition system still comes byte-for-byte from upstream and the hidden checks are derived from upstream invariants? Where exactly is the line between acceptable mechanical assistance and circular evaluation?
2. Is 15 non-canonical Tier-1 tasks stronger or weaker than 30 mixed tasks of which 20 are non-canonical? Argue from statistical power AND from contamination.
3. If I run the expert-solution false-reject experiment and the evaluator rejects some expert submissions, is that a fatal construct-validity result or a publishable calibration finding? What rejection rate is the boundary?
4. The 6 Tier-1 tasks have semantic_validation: unknown, meaning no bidirectional-identity record exists between their golden spec and the pinned upstream root. How much does that undermine the claim "the golden spec preserves the upstream transition system"? Is producing those records a blocker before running any agent?
5. Given the 250,000-token official limit, is that budget adequate for an agentic TLA+ specification task with a model-checking feedback loop, or will it truncate most runs and turn the experiment into a measurement of budget exhaustion? What evidence should the pilot collect to settle this?

Be decisive. Under 900 words. Do not write code. Do not edit any file.
