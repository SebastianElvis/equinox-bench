# EWD 687a Diffusing-Computation Termination

## Summary

This package imports the official TLA+ Examples model-checking instance of Dijkstra and Scholten's signaling scheme for detecting termination of a diffusing computation over a directed graph.

## Why selected

It adds a classic termination-detection lineage distinct from ring-token and snapshot-based algorithms. Per-edge message and acknowledgement accounting makes it sensitive to missing signals and premature termination claims.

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

The importer copied and hashed the root, dependency closure, configuration,
documentation, and licenses byte-for-byte. The graph library is pinned from
the official TLA+ CommunityModules repository because the protocol uses its
`Transpose` operator. SANY succeeds under TLA+ Tools 1.7.4; TLC reaches states
but encounters an upstream non-enumerable-sequence predicate. Package status
is `prompt_ready`.

**References.**

- [Immutable upstream model-checking root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/MCEWD687a.tla)
- [Immutable upstream protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/EWD687a.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/README.md)
- [EWD 687a manuscript](https://www.cs.utexas.edu/~EWD/transcriptions/EWD06xx/EWD687a.html)
- [Pinned official Examples corpus](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a)
