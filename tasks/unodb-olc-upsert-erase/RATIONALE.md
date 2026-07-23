# UNOdb optimistic-lock-coupling upsert and erase

## What it is

This task models the compare-and-set safety step of an upsert that decides to
erase a value in an optimistic-lock-coupled adaptive radix tree. It includes a
concurrent writer that can update, remove, or reinsert the same key.

## Why it is chosen

This is a production concurrent-data-structure protocol with a clear stale
observation hazard. It tests whether an agent preserves the release,
retraversal, version validation, retry, write-lock, erase, and absent-key
insert paths. The exact source config checks five meaningful invariants over
3,592 distinct states.

Only this stage is selected from the twelve related UNOdb OLC stages, so the
benchmark does not count small variations of one lineage as separate tasks.

## References

- [Pinned repository](https://github.com/unodb-dev/unodb/tree/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8)
- [Pinned TLA+ root](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/OLCUpsertErase.tla)
- [Pinned TLC config](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/OLCUpsertErase.cfg)
- [Upstream verification README](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/README.md)
- [Apache-2.0 license](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/LICENSE)

## Source status

The root, config, README, and license are copied byte-for-byte from commit
`7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8`. No transition, invariant,
constant, scope, constraint, or checker option is changed. The configured
liveness result remains diagnostic because the exact config uses a state
constraint. Semantic calibration is still required before official scoring.
