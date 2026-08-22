# Lock-free skip-list epoch reclamation

## Summary

This task models the lock-free skip list in minimalstdlib. It covers insert,
remove, find, garbage collection, soft deletion, physical unlinking, nested
reader sections, epoch advance, lagged retirement, and safe reclamation.

## Why selected

This is a strong memory-reclamation task because reclamation is part of the
data structure's real control flow. An agent must handle compare-and-swap
retries, per-thread phases, shared per-CPU reader slots, interrupt re-entry,
full-unlink eligibility, and epoch safety together. The source project
supplies detailed implementation mapping, a complete executable model, five
finite configs, safety checks, liveness checks, and a BSD-3-Clause license.

The configs are small enough for early evaluation but cover different risks:
general safety, interrupt re-entry, general progress, remove completion, and
remove-mark livelock.

No transition, property, or finite bound was added for this benchmark package.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The package copies the TLA+ root, all five source configs, the model README,
and the repository license byte-for-byte. Their hashes are recorded in
`hidden-eval-data/manifest.yaml`.

**References.**

- [Pinned repository](https://github.com/stephanfr/minimalstdlib/tree/2602e4eb394ce4644a4d50c786228a18ffe01a3b)
- [Executable specification](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla)
- [Operational model guide](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/README.md)
- [C++ implementation](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/include/lockfree/skiplist)
- [Safety config](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist_deadlock.cfg)
- [Interrupt re-entry config](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist_interrupt_reentrancy.cfg)
- [Liveness config](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist_liveness.cfg)
- [Remove liveness config](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist_remove_liveness.cfg)
- [Remove-mark livelock config](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist_remove_mark_livelock.cfg)
- [BSD-3-Clause license](https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/LICENSE)
