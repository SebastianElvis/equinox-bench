# Azure Fabric Completion Recovery

## Summary

This package imports Azure unbounded-storage's executable model of concurrent in-flight request tracking, exactly-once completion, zero-copy buffer release, and the connection lifecycle from bring-up through teardown and reconnection. Reused completion-slot identities carry generations so a late CQE from an old connection cannot be mistaken for the completion of a new occupant.

## Why selected

The model is an honest recoverable-concurrency task: an adversarial teardown fails outstanding requests, the registry and ring survive the connection, reconnection can reuse slots, and delayed old-generation completions must remain harmless. The recovery boundary and concurrent resource ownership are explicit in the source transition system. It is not being presented as persistent memory or crash-durable storage.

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

The root and configuration were introduced in the source repository by Jordan Olshevski in pull request 193. The audited files contain no LLM-generation or co-authorship marker, and the package preserves Microsoft's MIT license. All imported files are copied byte-for-byte and SHA-256 pinned. The committed configuration passes TLA+ Tools 1.7.4 with 11,625 distinct states, so the bounded execution passes; prompt certification remains pending.

**References.**

- [Immutable source executable root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.tla)
- [Immutable source TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.cfg)
- [Immutable unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [source pull request authored by Jordan Olshevski](https://github.com/Azure/unbounded/pull/193)
- [Pinned source repository](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
