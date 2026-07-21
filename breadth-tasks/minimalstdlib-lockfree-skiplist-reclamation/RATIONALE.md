# Lock-free skip-list epoch reclamation

## What it is

This task models the lock-free skip list in minimalstdlib. It covers insert,
remove, find, garbage collection, soft deletion, physical unlinking, nested
reader sections, epoch advance, lagged retirement, and safe reclamation.

## Why it is chosen

This is a strong memory-reclamation task because reclamation is part of the
data structure's real control flow. An agent must handle compare-and-swap
retries, per-thread phases, shared per-CPU reader slots, interrupt re-entry,
full-unlink eligibility, and epoch safety together. The upstream project
supplies detailed implementation mapping, a complete executable model, five
finite configs, safety checks, liveness checks, and a BSD-3-Clause license.

The configs are small enough for early evaluation but cover different risks:
general safety, interrupt re-entry, general progress, remove completion, and
remove-mark livelock.

No transition, property, or finite bound was added for this benchmark package.

## References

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

## Imported files

The package copies the TLA+ root, all five upstream configs, the model README,
and the repository license byte-for-byte. Their hashes are recorded in
`breadth-task.yaml`.
