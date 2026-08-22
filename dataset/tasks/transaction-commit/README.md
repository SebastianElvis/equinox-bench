# Transaction Commit: curation rationale

## Summary

This task reconstructs the safety-only Two-Phase Commit state machine from
Gray and Lamport's transaction-commit treatment. It exposes resource-manager
states, the transaction manager's decision and processed-Prepared set, and
the monotone sent-message set. The observable protocol has seven independently
testable actions and separates sending a Prepared message from the manager
processing it.

## Why selected

Transaction commit is a foundational distributed-protocol problem and a
useful medium-difficulty development anchor. Plausible but wrong
formalizations commonly conflate “sent” with “received”, commit after only
some participants prepare, allow both decision broadcasts, treat an RM abort
as a message in this simplified module, or claim progress in a model whose
source specifies only safety. Those errors are behavioral and can be
distinguished without textual comparison.

The task also tests an important modeling distinction. `TCommit.tla` is an
abstract contract over `rmState`; `TwoPhase.tla` is an operational 2PC
implementation and asserts refinement to that contract. This benchmark asks
for the latter. It does not model coordinator failure, recovery, stable
storage, or the blocking behavior of real crash-prone 2PC, so it makes no
claim about them.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

- `Prepared` sent versus processed by the manager (`msgs` versus
  `tmPrepared`).
- All participants processed versus only a nonempty subset.
- A local spontaneous abort versus an Abort broadcast.
- Stable, mutually exclusive manager decisions.
- Persistent-message membership before a receive action.
- Safety-only behavior rather than invented fairness or termination.

**Scope and assumptions.**

- Edge: one RM, isolating local transition and repeated-receipt behavior.
- Small: two RMs, the minimum scope that can expose a mixed commit/abort
  consistency violation.
- Medium: three RMs, adding independent preparation/processing interleavings
  and partial manager knowledge.

These are genuinely different participant scopes, not renamed constants.
All are exhaustive and comfortably below the published resource limits.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The operational state machine is audited against `TwoPhase.tla` at the pinned
official TLA+ Examples revision. Its abstract refinement target is audited
against the colocated `TCommit.tla`. The primary paper supplies the protocol
interpretation and, crucially, the boundary between formal safety and
informally discussed progress. New prose and independent hidden predicates
were authored for this benchmark.

**References.**

- Jim Gray and Leslie Lamport, “Consensus on Transaction Commit,” *ACM
  Transactions on Database Systems* 31(1), 2006, pp. 133–160,
  [DOI](https://doi.org/10.1145/1132863.1132867),
  [open arXiv record](https://arxiv.org/abs/cs/0408036). Sections 2–3 define
  transaction commit and 2PC; the appendix gives safety specifications and
  explicitly leaves progress informal.
- TLA+ Examples, pinned revision
  [`47b0e2c`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit):
  `TCommit.tla` is the abstract contract and `TwoPhase.tla` is the audited
  operational source module. The repository is MIT licensed.
