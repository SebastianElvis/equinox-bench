# aiorwlock reader-writer lock: curation rationale

## Summary

The task models the reader-writer lock in the production `aiorwlock`
library. Many tasks may hold a read lock at the same time. Only one task may
hold a write lock. A task that holds a write lock may add a read hold on top
of it. This combined hold later releases back to a plain write hold or a
plain read hold.

## Why selected

The task links the benchmark to a deployed asyncio library. It is small, but
it has one sharp edge: the write-then-read combined hold. A candidate must
get the release order right, or it will let two writers hold the lock at
once, or let a release drop the wrong count.

## Key semantic discriminators

- many tasks may hold read at the same time;
- a write hold needs every task to be unlocked first;
- a task in write mode may add a read hold and enter the combined mode;
- a release from the combined mode keeps the other mode active;
- the `Finished` step only fires once every task has finished.

## Provenance

The oracle follows `spec/aiorwlock.tla` in the `aio-libs/aiorwlock`
repository at pinned commit `62c1978c406fba5517b26f1b12d346b7579104c4`,
Apache-2.0 license. The frozen oracle keeps the source spelling `RAquire`
and `WAquire`, and keeps the source invariant name `TypeOK`. The source
names its init predicate `LockInit`, not `Init`. The frozen oracle adds one
line, `Init == LockInit`, so the scorer can find the benchmark's canonical
entry-point name. This adds a name; it changes no transition. This task
entered the benchmark through the intake pipeline described in
`docs/ARTIFACT-FIRST-DATASET.md`: the importer pinned the source commit,
copied the executable root and its dependency closure byte for byte, and
recorded a SHA-256 digest for each copied file. `curation/sources/
aiorwlock-current-production/SOURCE-AUDIT.md` records that provenance.

Curator status is `prompt_ready`. The task has a public prompt and a small
finite configuration, but it does not yet have hidden traces, mutants, or a
private check suite. Full curation must add those, plus a canonical `Safety`
operator mapping for the source's `LockInv` invariant, before this task can
move to `draft`.

## References

- [Upstream executable root](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/spec/aiorwlock.tla)
- [Upstream documentation](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/README.rst)
- [Pinned upstream repository](https://github.com/aio-libs/aiorwlock/tree/62c1978c406fba5517b26f1b12d346b7579104c4)
