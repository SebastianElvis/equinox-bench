# Azure engine reclamation and crash recovery

## Summary

This source Microsoft/Azure model specifies the lifecycle of storage-engine
data pages under concurrent readers, overwrites, eviction, deferred
reclamation, write failure, and crash recovery. Readers pin pages before
publication; retired pages remain unavailable to the allocator until the last
pin is released. Because the allocator bitmap is ephemeral, recovery rebuilds
it by traversing the persistent B-tree root.

## Why selected

The model combines two benchmark-relevant obligations that are often assessed
separately: safe concurrent reclamation and reconstruction of volatile
allocator metadata after a crash. Its source TLC configuration is executable,
and its invariants cover use-after-free, double allocation, commit-before-free,
failed-write isolation, and recovery soundness.

This is a storage-engine page lifecycle rather than a canonical recoverable
lock-free object. It nevertheless fits the persistent/recoverable concurrency
category because reclamation safety depends on the interaction between
concurrent readers, allocator reuse, committed persistent roots, and crash-time
reconstruction.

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
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The package pins `https://github.com/Azure/unbounded` at revision `158bc99c9084edfb9135fc25375a623c2e46e00b`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source specification](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.tla)
- [Pinned source TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.cfg)
- [Pinned storage-engine documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned repository revision](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
