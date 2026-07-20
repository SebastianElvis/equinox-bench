# Azure Fabric Completion Recovery

## What it is

This package imports Azure unbounded-storage's executable model of concurrent in-flight request tracking, exactly-once completion, zero-copy buffer release, and the connection lifecycle from bring-up through teardown and reconnection. Reused completion-slot identities carry generations so a late CQE from an old connection cannot be mistaken for the completion of a new occupant.

## Why it is chosen

The model is an honest recoverable-concurrency task: an adversarial teardown fails outstanding requests, the registry and ring survive the connection, reconnection can reuse slots, and delayed old-generation completions must remain harmless. The recovery boundary and concurrent resource ownership are explicit in the upstream transition system. It is not being presented as persistent memory or crash-durable storage.

## References

- [Immutable upstream executable root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.tla)
- [Immutable upstream TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.cfg)
- [Immutable unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Upstream pull request authored by Jordan Olshevski](https://github.com/Azure/unbounded/pull/193)
- [Pinned upstream repository](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)

## Provenance and status

The root and configuration were introduced in the upstream repository by Jordan Olshevski in pull request 193. The audited files contain no LLM-generation or co-authorship marker, and the package preserves Microsoft's MIT license. All imported files are copied byte-for-byte and SHA-256 pinned. The committed configuration passes TLA+ Tools 1.7.4 with 11,625 distinct states, so package status is `smoke_validated`; prompt certification remains pending.
