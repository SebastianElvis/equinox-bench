# Source-to-model audit

## Audited source

The model is derived from Nikolaev and Ravindran, “Snapshot-Free,
Transparent, and Robust Memory Reclamation for Lock-Free Data Structures,”
PLDI 2021 ([DOI](https://doi.org/10.1145/3453483.3454090),
[arXiv](https://arxiv.org/abs/1905.07903)). The implementation cross-check is
the authors' `hyaline/` tree at commit
[`64f944145184e8fb13c3ca12584f8f5ee7e6ff9c`](https://github.com/rusnikola/lfsmr/tree/64f944145184e8fb13c3ca12584f8f5ee7e6ff9c/hyaline).

The paper manuscript's notice does not grant public redistribution. It remains
private and is not copied into this package. The implementation repository has
no root license; individual Hyaline files carry BSD-2-Clause notices. This
task copies no implementation code.

## Mechanism mapping

- The slot active count and entry handle are updated by one atomic `Enter`.
- `PublishSlot` increments a per-slot list stamp and snapshots entrants into
  explicit `owed` obligations. `batchRefs` is always the cardinality of
  unacknowledged obligations.
- `BeginLeave`, `Acknowledge`, and `FinishLeave` split traversal while
  preserving the exact captured set.
- Batch `minBirth` is the minimum member birth. `Touch` monotonically raises
  `accessEra`; publication skips only a strictly older access era.
- Every held batch has its own `protectedSlot[client][batch]` and
  `protectedEra[client][batch]`. The multihold exhaustive scope prevents one
  later touch from silently replacing an unrelated protection.
- `MarkUnusable` requires threshold evidence and all current occupants to be
  stalled. `GrowDirectory` unions a fresh slot into `enabledSlots`, so old
  blocks remain visible.

## Temporal interpretation

Allocation occurs at `Allocate`; logical retirement occurs at `AddNode`;
publication linearizes separately in each slot at `PublishSlot`; an entrant's
obligation ends at its unique `Acknowledge`; and physical reclamation occurs
at `Reclaim`. A published batch with no reference debt is still protected by
any explicit held record.

Progress is conditional aggregate progress. Weak fairness applies only to
already-enabled publication, leave traversal, directory growth, and
reclamation continuations. The abstraction does not claim wait-freedom,
real-time bounds, exact amortized complexity, weak-memory compilation, or
unbounded growth.

## Machine evidence and remaining review

The final task digest is recorded outside the task package in the fact sheet
and machine-result files, avoiding a self-referential package hash. The oracle
exhausts small, medium, singleton, and two-held-batch scopes.
Reachability checks cover entry, touch, insertion, acknowledgement,
stalled-slot avoidance, growth, reclamation, and simultaneous independent
protections.

The public contract defines exact aliases for the four node lifecycle strings,
the five batch lifecycle strings, the four client phase strings, and the two
unions with the distinguished non-string value `None`. Contract lint checks
all 24 observables and five aliases without error.

Twenty positive and twenty negative projected traces are freshly machine
audited with no failure. Fourteen retained, non-equivalent mutants are freshly
killed at the common evaluated digest
`sha256:f4547897b1032d308eb6dda55601f351ce7052bd4fcf3ddf3d4673a285a46e08`;
recording their result hashes produces the frozen package. Six temporal
cases cover independently fair progress, candidate-Spec progress, completely
unfair stuttering, and individually omitted publication, leave, and
reclamation fairness.

The direct TLA+ oracle and genuine translated PlusCal implementation both pass
all ten gates in evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
at the frozen digest and each report 747,390 TLC distinct states across
checks. Controlled `Safety == FALSE` and `Liveness == FALSE` submissions fail
only their respective mandatory gate, proving that both candidate-authored
property operators are executed independently of the hidden authoritative
properties.

Evidence:

- `curation/mutants/scored-004/direct-final-score.json`
- `curation/mutants/scored-004/pluscal-final-score.json`
- `curation/mutants/scored-004/trace-audit-refreeze.json`
- `curation/mutants/scored-004/audit.json`
- `curation/mutants/scored-004/results-refreeze/`
- `curation/mutants/scored-004/safety-false-refreeze.json`
- `curation/mutants/scored-004/liveness-false-refreeze.json`

The task remains pending independent source/model review, adjudication,
lexical-leakage review, and blind reconstruction.
