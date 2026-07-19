# Artifact analysis: 2PC with backup transaction manager

## Identity

- Corpus: official [TLA+ Examples](https://github.com/tlaplus/Examples)
- Pinned directory:
  [`transaction_commit`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit)
- Pinned source:
  [`2PCwithBTM.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/2PCwithBTM.tla)
- Upstream license:
  [MIT](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- Source modification history: created in 2011 and last modified in 2017.

## Operational model

The artifact is a genuine PlusCal algorithm with a resource-manager process
per participant, a primary transaction manager, and a backup transaction
manager. Resource managers prepare, decide, or optionally fail. The primary
chooses commit from unanimous prepared evidence or abort from aborted/failed
evidence. If enabled, its next step hides the recorded decision. The backup
reconstructs commit from unanimous prepared evidence or any already committed
participant, and reconstructs abort from aborted/failed evidence only when no
participant has committed.

All three process families are weakly fair. The published invariant forbids a
committed resource manager from coexisting with an aborted one; termination
requires every generated process control location to reach `Done`.

## Benchmark boundary

The benchmark is an audited behavioral projection, not a byte-level recovery
task. It:

- renames resource managers to workers and neutralizes all state labels;
- exposes only worker and manager state, hiding PlusCal control locations and
  the auxiliary `primaryFailed` flag;
- splits source process alternatives into ten named public actions;
- treats a disabled failure alternative as ordinary temporal stuttering;
- retains the one-failure bound and the backup's asymmetric evidence rules;
  and
- expresses termination over observable terminal states rather than `pc`.

These choices preserve the transition distinctions needed for NL-to-TLA+
evaluation while preventing exact textual reproduction from being the scoring
criterion.
