# EWD 687a Diffusing-Computation Termination

## Summary

This package imports the official TLA+ Examples model-checking instance of Dijkstra and Scholten's signaling scheme for detecting termination of a diffusing computation over a directed graph.

## Why selected

It adds a classic termination-detection lineage distinct from ring-token and snapshot-based algorithms. Per-edge message and acknowledgement accounting makes it sensitive to missing signals and premature termination claims.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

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

The source importer copied and hashed the root, dependency closure, configuration,
documentation, and licenses byte-for-byte. The graph library is pinned from
the official TLA+ CommunityModules repository because the protocol uses its
`Transpose` operator. SANY succeeds under TLA+ Tools 1.7.4; TLC reaches states
but encounters an source non-enumerable-sequence predicate. Package status
is `prompt_ready`.

**References.**

- [Immutable source specification-checking root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/MCEWD687a.tla)
- [Immutable source protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/EWD687a.tla)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/README.md)
- [EWD 687a manuscript](https://www.cs.utexas.edu/~EWD/transcriptions/EWD06xx/EWD687a.html)
- [Pinned official Examples dataset](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a)
