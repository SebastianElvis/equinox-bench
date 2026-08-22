# Byzantine Paxos consensus abstraction

## Summary

This module defines the consensus and Byzantine quorum foundations used by the source Byzantine Paxos proof models.

## Why selected

It anchors Byzantine agreement with proof-library-backed quorum properties and a finite checker configuration.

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
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the complete locally resolved dependency closure, declared configurations, documentation, and all source-specific license files byte-for-byte. Any nested modules remain in their authoritative primary source files.

Package status: `prompt_ready`. The abstract consensus reconstruction is
grounded in the pinned, extensively documented module. Hidden behavior tests
are not yet attached.

**References.**

- [Immutable executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/Consensus.tla)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md)
- [Pinned TLAPM proof-library provider](https://github.com/tlaplus/tlapm/tree/fd3988fc4e930565e0fa118158055448673dbcd2/library)
- [Pinned TLA+ CommunityModules provider](https://github.com/tlaplus/CommunityModules/tree/a20cc8eb2ee6e7140848ca511040cf283e9d7256/modules)
- [Pinned TLA+ Examples revision](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
