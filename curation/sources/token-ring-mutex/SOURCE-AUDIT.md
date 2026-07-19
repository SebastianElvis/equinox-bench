# Transferable-token mutual exclusion: source and rights audit

## Primary lineage source

- Alain J. Martin, “Distributed Mutual Exclusion on a Ring of Processes,”
  California Institute of Technology technical report, published 1984.
  DOI: <https://doi.org/10.7907/t0t4e-aq296>.
  Repository record:
  <https://authors.library.caltech.edu/records/t0t4e-aq296>.

The repository describes masters sharing a critical section, servers connected
in a ring, and three solutions based on a unique privilege in that ring. This
is the closest direct source for the task's unique-token mutual-exclusion
lineage.

## Background source

- Edsger W. Dijkstra, “Self-stabilizing Systems in Spite of Distributed
  Control,” *Communications of the ACM* 17(11), 1974.
  DOI: <https://doi.org/10.1145/361179.361202>.

Dijkstra is cited only as historical background for privilege circulation in
a ring. The task does not implement Dijkstra's local rules and does not claim
self-stabilization.

## Semantic audit

This task is a new finite abstraction, not a faithful transcription of either
source and not an artifact-backed task. It preserves a single token, explicit
request/wait/critical phases, mutual exclusion, and fair circulation. It
deliberately omits channel contents, server processes, probes, failures,
stabilization from illegitimate states, and message-level behavior.

The largest departure is topology. The model has only a finite `Proc` set and
no public successor operator. `Pass(p)` transfers the token nondeterministically
to any member of `Proc \ {p}`. Consequently, “ring” names the literature
lineage and does not assert that the executable model enforces neighbor-only
transfer. This limitation must remain visible in the public rationale; the task
should be renamed in a future compatibility-breaking dataset revision if exact
ring topology becomes a selection requirement.

The task's fairness is benchmark-authored: weak fairness for `Enter` and
`Exit`, and strong fairness for `Pass`. It is chosen so a holder cannot
repeatedly make transfer enabled without eventually transferring, while a
waiting process is guaranteed eventual entry. No claim is made that these
exact fairness clauses are theorem statements from the cited reports.

## Why selected

The task is an anchor for translating concise prose into a typed state machine.
Despite its small state space, it distinguishes four phase-specific actions,
ownership guards, two linked safety conditions, and weak-versus-strong
fairness. It is suitable for early harness calibration, not as evidence that an
agent can reconstruct a full published token-ring protocol.

## Rights

The Caltech repository record grants individual educational, research, and
non-commercial reproduction, distribution, display, and performance. No source
PDF or source prose is copied into the benchmark task. The Dijkstra paper is
cited bibliographically only.

The benchmark prompt and rationale are newly authored under CC BY 4.0. The
oracle, witnesses, mutants, and harness-facing evidence are new code under
Apache-2.0.

## Disposition

Selected for the public development split as an expert-designed anchor,
machine-audited but pending independent expert review. It must not be counted
among artifact-backed tasks.
