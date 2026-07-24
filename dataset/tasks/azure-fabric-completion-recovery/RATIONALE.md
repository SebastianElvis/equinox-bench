# Azure Fabric Completion Recovery

## Summary

This package imports Azure unbounded-storage's executable model of concurrent in-flight request tracking, exactly-once completion, zero-copy buffer release, and the connection lifecycle from bring-up through teardown and reconnection. Reused completion-slot identities carry generations so a late CQE from an old connection cannot be mistaken for the completion of a new occupant.

## Why selected

The model is an honest recoverable-concurrency task: an adversarial teardown fails outstanding requests, the registry and ring survive the connection, reconnection can reuse slots, and delayed old-generation completions must remain harmless. The recovery boundary and concurrent resource ownership are explicit in the upstream transition system. It is not being presented as persistent memory or crash-durable storage.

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

The root and configuration were introduced in the upstream repository by Jordan Olshevski in pull request 193. The audited files contain no LLM-generation or co-authorship marker, and the package preserves Microsoft's MIT license. All imported files are copied byte-for-byte and SHA-256 pinned. The committed configuration passes TLA+ Tools 1.7.4 with 11,625 distinct states, so package status is `smoke_validated`; prompt certification remains pending.

**References.**

- [Immutable upstream executable root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.tla)
- [Immutable upstream TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.cfg)
- [Immutable unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Upstream pull request authored by Jordan Olshevski](https://github.com/Azure/unbounded/pull/193)
- [Pinned upstream repository](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
