# Azure engine reclamation and crash recovery

## Summary

This upstream Microsoft/Azure model specifies the lifecycle of storage-engine
data pages under concurrent readers, overwrites, eviction, deferred
reclamation, write failure, and crash recovery. Readers pin pages before
publication; retired pages remain unavailable to the allocator until the last
pin is released. Because the allocator bitmap is ephemeral, recovery rebuilds
it by traversing the persistent B-tree root.

## Why selected

The model combines two benchmark-relevant obligations that are often assessed
separately: safe concurrent reclamation and reconstruction of volatile
allocator metadata after a crash. Its upstream TLC configuration is executable,
and its invariants cover use-after-free, double allocation, commit-before-free,
failed-write isolation, and recovery soundness.

This is a storage-engine page lifecycle rather than a canonical recoverable
lock-free object. It nevertheless fits the persistent/recoverable concurrency
category because reclamation safety depends on the interaction between
concurrent readers, allocator reuse, committed persistent roots, and crash-time
reconstruction.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/Azure/unbounded` at revision `158bc99c9084edfb9135fc25375a623c2e46e00b`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream specification](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.tla)
- [Pinned upstream TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.cfg)
- [Pinned storage-engine documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned repository revision](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
