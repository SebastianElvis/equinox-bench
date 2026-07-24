# Byzantine Paxos consistency proof model

## Summary

This executable root composes Byzantine Paxos consistency reasoning with the upstream Paxos consensus proof structure.

## Why selected

It contributes a difficult multi-module Byzantine safety task rather than a simplified curator-written protocol.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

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
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The artifact importer copied the complete locally resolved dependency closure, declared configurations, documentation, and all source-specific license files byte-for-byte. Any nested modules remain in their authoritative primary source files.

Package status: `prompt_ready`. The Byzantine Paxos operational reconstruction
is grounded in the pinned, extensively documented module. Hidden semantic
tests are not yet attached.

**References.**

- [Immutable executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/BPConProof.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md)
- [Pinned TLAPM proof-library provider](https://github.com/tlaplus/tlapm/tree/fd3988fc4e930565e0fa118158055448673dbcd2/library)
- [Pinned TLA+ CommunityModules provider](https://github.com/tlaplus/CommunityModules/tree/a20cc8eb2ee6e7140848ca511040cf283e9d7256/modules)
- [Pinned TLA+ Examples revision](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
