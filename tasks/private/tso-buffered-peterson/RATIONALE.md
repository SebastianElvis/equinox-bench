# Peterson-style exclusion over x86-TSO store buffers

## Summary

Two threads execute a bounded Peterson-style lock while their stores first
enter per-thread FIFO buffers. Full fences drain an issuing buffer before its
loads, and release writes may remain buffered while the next acquisition
begins.

## Why selected

Weak-memory formalization is qualitatively different from ordinary
interleaving. A specification can look like Peterson's algorithm and still be
wrong if it makes stores immediately visible, flushes out of order, treats a
fence as a no-op, or loses the buffered release between rounds. This task adds
needed PPoPP/PLDI-style shared-memory coverage to a pilot dominated by
distributed protocols.

## Key semantic discriminators

Each store appends to only the issuing thread's FIFO; only the oldest entry may
flush; a fence advances only with an empty local buffer; the victim store names
the issuing thread; reads snapshot shared memory after the fence; entry uses
both snapshots; exit buffers a false intent rather than updating memory
atomically; and a new round can queue behind that pending release.

## Provenance

The memory behavior is derived from the CeCILL-B Herdtools7 x86 `SB`, `MP`,
and `mfence` litmus catalogue pinned in the source registry. The lock lineage
is Peterson mutual exclusion, cross-checked against the MIT-licensed official
TLA+ Examples model. The prompt, finite TSO module, oracle, traces, and mutants
are newly authored benchmark material.

## References

- [Pinned Herdtools7 x86 litmus catalogue](https://github.com/herd/herdtools7/tree/d7aeb2e97b410e15029133bc37ce287b7068ca89/catalogue/x86)
- [Official TLA+ Peterson model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Peterson.tla)
