# Hazard-protected lock-free sentinel queue

## Summary

Two threads execute bounded pushes and pops on a Michael–Scott linked queue
while a finite allocator reuses physical node addresses. Each thread has two
hazard slots, detached sentinels are retired, and reclamation uses an
incrementally collected hazard snapshot.

## Why selected

This task composes two protocols that are often verified separately:
linearizable queue helping and safe memory reclamation. A plausible model can
get FIFO behavior right while permitting use-after-free, ABA, premature
retirement, unsafe tail lag, or a scan that observes hazards atomically. It
therefore tests the cross-component formalization weakness reported by recent
specification benchmarks and adds PODC/OOPSLA-style concurrent data-structure
coverage.

## Key semantic discriminators

Push linearizes when a fresh node is linked, not when tail is swung. Nonempty
pop linearizes when head advances, and the old sentinel is retired only after
tail no longer names it. Protection is publish then validate: merely writing a
hazard slot is insufficient. A scan observes each thread separately, and only
its completed snapshot controls reclamation. A late stale hazard publication is
allowed, but it cannot authorize dereference after the address generation has
changed.

## Provenance

Queue behavior comes from Michael and Scott, PODC 1996
(`10.1145/248052.248106`); reclamation comes from Michael, IEEE TPDS 2004
(`10.1109/TPDS.2004.8`). Their integration is cross-checked against the
BSD-3-Clause Iris/Rocq artifact for Jung et al., OOPSLA 2023
(`10.1145/3622827`), pinned in the source registry. The prompt and finite TLA+
oracle are newly authored benchmark material.

## References

- [Michael and Scott, PODC 1996](https://doi.org/10.1145/248052.248106)
- [Michael, Hazard Pointers, TPDS 2004](https://doi.org/10.1109/TPDS.2004.8)
- [Mechanized OOPSLA 2023 artifact](https://github.com/kaist-cp/smr-verification/tree/53fdc1648c17c5527c2499ed0ad10d55c01e1344/theories/hazptr)
