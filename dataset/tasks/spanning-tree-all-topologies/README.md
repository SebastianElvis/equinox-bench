# Spanning Tree over All Finite Topologies

## Summary

This package imports Leslie Lamport's exhaustive topology-checking variant of the spanning-tree protocol. Unlike the fixed-graph model, the edge relation is an initial-state variable ranging over every graph on the configured nodes.

## Why selected

It is a genuine behavior variant that quantifies over topology rather than changing wording. That exposes topology-sensitive mistakes and exercises the coordination category without duplicating a fixed graph instance.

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

The package preserves the official root, exhaustive configuration,
explanatory files, dependency closure, and license byte-for-byte. The pinned
four-node exhaustive configuration passes TLA+ Tools 1.7.4 with 3,984
distinct states. Package status is `prompt_ready`.

**References.**

- [Immutable source executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.tla)
- [Immutable source exhaustive configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest4Nodes.cfg)
- [Immutable source explanatory document](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.pdf)
- [Pinned official Examples family](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree)
