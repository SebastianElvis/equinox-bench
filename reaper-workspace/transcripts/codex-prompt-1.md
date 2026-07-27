You are reviewing the design of a benchmark paper before we commit compute and money to the evaluation. Be adversarial and concrete. I want technical disagreement where you have it, not agreement.

CONTEXT (all verified from the repo you are in, /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo):

The artifact is TLA-AgentBench: it evaluates whether coding agents can translate a natural-language description of a concurrent or distributed protocol into an executable TLA+ specification. Target venue: ACL Rolling Review, main track, long paper (8 content pages, anonymous).

Construction method (artifact-first): every golden spec is an existing, externally maintained TLA+ artifact imported byte-for-byte from a pinned revision. The benchmark never writes protocol transitions. It adds only: a mechanically generated module namespace and observable alias set, finite TLC configs when upstream lacks one, hidden properties derived from upstream invariants, mechanically generated mutants, and a natural-language prompt derived from upstream prose by a curator who has not read the golden spec.

Corpus facts (207 task packages):
- 126 distributed, 81 concurrent, across 12 categories; 207 distinct lineages; 52 upstream repositories.
- Licenses: 195 permissive, 3 GPL-only, 3 CC, 6 pending.
- Median task: 6 imported files, 14.9 KB of TLA+, 192 root-module lines. Prompts: median 457 words (range 163-1636).
- Five fail-closed suitability properties per task (source_record, bounded_execution, task_definition, semantic_validation, evaluator_validation), each satisfied / not_satisfied / unknown. Missing analysis is never an implicit pass.
- Provenance: tlaplus/Examples supplies 83 tasks (40.1%); the wider canonical class is 90 (43.5%); obscure or industrial sources supply 117 (56.5%).

Evaluator design: scoring is behavioral, not textual. Gates include package validity, SANY build, bounded TLC execution, action reachability, positive-trace inclusion and negative-trace exclusion after observable projection, hidden safety invariants, candidate-level fairness checks, and retained semantic mutants that the candidate must distinguish. The evaluator runs in a network-disabled container and is never mounted during generation.

THE PROBLEM: a complete evaluator package (13-26 hidden checks, 40+ audited traces, 12+ retained mutants, up to 8 fairness lassos, 30-46 files) exists for only 6 of 207 tasks. Another 20 tasks have a satisfied semantic-validation record but no evaluator package. The 34 per-task scripts that built the existing 6 packages were deleted in a refactor and must be rebuilt as one general command to grow the set.

WORSE: all 6 evaluator-complete tasks come from tlaplus/Examples, the most contaminated slice. Their golden specs are public and plausibly in the training data of every model we plan to evaluate.

PLANNED EVALUATION: 4 agents (Claude Code with claude-opus-5 and claude-sonnet-5; Codex CLI with gpt-5.6-sol and gpt-5.6-terra), 3 seeds each, under an official per-run budget of 5400 s wall clock, 20 M tokens, 300 tool calls, 8 CPUs, 16 GB. Two tiers: Tier 1 = fully scored on evaluator-complete tasks; Tier 2 = build/execution/interface gates on the 20 semantically validated tasks.

QUESTIONS. Answer each with a clear position and your reasoning. Number your answers.

1. Is a 6-task fully-scored tier publishable at ACL main track if the wider tier covers 20-26 tasks? What is the minimum Tier-1 size you would accept as a reviewer, and why that number?
2. Given all 6 Tier-1 tasks are from a public corpus, what is the strongest contamination control we can actually run? Rank the options: (a) grow Tier 1 with obscure/industrial sources only, (b) measure memorization directly by prompting for the upstream module verbatim, (c) lexical n-gram overlap between candidate output and the public golden spec, (d) a held-out private split, (e) report contamination as a limitation and move on.
3. Is "artifact-first construction, never write protocol transitions" a real contribution or just careful engineering? What would make it a contribution a reviewer cites?
4. The five-property fail-closed record is unusual for a benchmark. Is that a paper-worthy contribution, a methods detail, or appendix material?
5. What is the single result that would make this paper accepted, and what is the single result that would make it rejected? Be specific about numbers.
6. If agents score near zero on every Tier-1 task, is the paper still publishable? What analysis turns a floor result into a contribution?
7. What am I not asking that I should be?

Keep it under 1200 words. Do not write code. Do not edit any file.
