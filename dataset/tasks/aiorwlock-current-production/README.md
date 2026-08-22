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

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

- many tasks may hold read at the same time;
- a write hold needs every task to be unlocked first;
- a task in write mode may add a read hold and enter the combined mode;
- a release from the combined mode keeps the other mode active;
- the `Finished` step only fires once every task has finished.

**Scope and assumptions.**

These configurations define machine-checking scopes. They do not change the protocol behavior.

- `small`: `task-input/configurations/small.cfg` with a 60-second timeout and a 100000-state limit.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source module follows `spec/aiorwlock.tla` in the `aio-libs/aiorwlock`
repository at pinned commit `62c1978c406fba5517b26f1b12d346b7579104c4`,
Apache-2.0 license. The pinned source module keeps the source spelling `RAquire`
and `WAquire`, and keeps the source invariant name `TypeOK`. The source
names its init predicate `LockInit`, not `Init`. The pinned source module adds one
line, `Init == LockInit`, so the scorer can find the benchmark's canonical
entry-point name. This adds a name; it changes no transition. This task
entered the benchmark through the source import process described in
`docs/DATASET.md`: the importer pinned the source commit,
copied the executable root and its dependency closure byte for byte, and
recorded a SHA-256 digest for each copied file.
`source-records/SOURCE-AUDIT.md` records that source record.

Curator status is `prompt_ready`. The task has a public prompt and a small
finite configuration, but it does not yet have hidden traces, mutants, or a
private check suite. Full curation must add those, plus a canonical `Safety`
operator mapping for the source's `LockInv` invariant, before this task can
move to `draft`.

**References.**

- [source executable root](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/spec/aiorwlock.tla)
- [source documentation](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/README.rst)
- [Pinned source repository](https://github.com/aio-libs/aiorwlock/tree/62c1978c406fba5517b26f1b12d346b7579104c4)
