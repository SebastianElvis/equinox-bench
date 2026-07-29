# Clarified Goal

## Goal

Write a research paper about TLA-AgentBench, a benchmark that evaluates whether
coding agents can translate a natural-language description of a concurrent or
distributed protocol into an executable TLA+ specification. Produce LaTeX and
compile it to PDF in `paper/`.

## Decisions from the user (2026-07-25)

| Question | Answer |
|---|---|
| Venue | ACL Rolling Review (ARR). Main track. Long paper: 8 pages of content, unlimited references, appendix allowed, anonymous submission. |
| Budget | Money approved. Use the local Claude Code CLI and Codex CLI. |
| Models | Claude Opus 5 and Claude Sonnet 5 through Claude Code; GPT 5.6 Sol and GPT 5.6 Terra through Codex. |
| Run budget | Follow related work. The evaluation system already defines an official budget: 5400 s wall clock, 20 M tokens, 300 tool calls, 8 CPUs, 16 GB. |
| Evaluation depth | Full evaluation, not a pilot. |
| Dataset size | A subset is acceptable. Prefer few well-designed tasks over many weak ones. The agent selects the subset. |
| Release | Everything stays private for now. The user creates an anonymous repository at submission time. |
| Paper location | `paper/` in this repository. |

## Contribution claim

1. An source-pinning construction method for formal-specification tasks. Every
   golden spec is an existing, externally maintained TLA+ file, imported
   byte-for-byte from a pinned revision. The benchmark adds a prompt, an
   observable interface, and a private evaluator. It never writes protocol
   transitions.
2. A dataset of 207 curated task packages with explicit-error suitability records
   over five dataset properties, covering 2 domains and 12 categories.
3. A private evaluator that scores a candidate specification by behavior, not
   by text: bounded execution, action reachability, positive and negative trace
   inclusion, hidden safety invariants, candidate-level fairness checks, and
   retained behavior mutants.
4. A full evaluation of four frontier coding agents.

## Evaluation design

Two tiers, because the checks need different curator files.

- **Tier 1, fully scored.** Tasks with a complete evaluator package. Six exist
  today: `chang-roberts-election`, `priority-message-resource-pool`,
  `readers-writers-fifo`, `ring-credit-termination`, `sequence-ring-multicast`,
  `transaction-commit`. Each holds 13 to 26 hidden checks, 40 or more audited
  traces, 12 or more retained mutants, and up to 8 fairness lassos. This tier is
  the paper's headline result and must grow before submission.
- **Tier 2, build and execution checks.** The 20 tasks with a satisfied behavior
  validation record but no evaluator package. These score package validity,
  SANY parsing, TLC execution, action coverage, and observable-interface
  conformance. This tier measures how far an agent gets before behavioral
  scoring applies.

Four agents times three seeds gives 72 Tier-1 runs and 240 Tier-2 runs.

## Critical path

1. Finish the dataset bounded-execution re-run and adopt the records. The paper
   reports the resulting property counts.
2. Grow Tier 1. Commit #16 deleted the 34 per-task evidence scripts that built
   the existing six evaluator packages. Rebuilding them as one general command
   is the largest engineering item and the main risk to the schedule.
3. Validate the end-to-end run path with one scored agent run.
4. Run the full evaluation.
5. Write and compile the paper.

## Success criteria

- `paper/main.pdf` compiles with the ARR template inside the page limit.
- Every number in the paper comes from a committed record in `results/` or
  `dataset/`, not from prose.
- The evaluation reports pass@1 and pass@3 per agent with per-check breakdowns.
- No hidden check, trace, mutant, or private module name appears in the paper.
