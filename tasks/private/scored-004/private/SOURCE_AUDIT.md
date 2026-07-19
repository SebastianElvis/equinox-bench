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

The oracle exhausts small, medium, singleton, and two-held-batch scopes.
Reachability checks cover entry, touch, insertion, acknowledgement,
stalled-slot avoidance, growth, reclamation, and simultaneous independent
protections. Forty projected traces are machine audited. The retained mutant
suite targets every mapping above.

The task remains pending independent source/model review, adjudication,
lexical-leakage review, and blind reconstruction.
