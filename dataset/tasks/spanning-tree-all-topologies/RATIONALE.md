# Spanning Tree over All Finite Topologies

## Summary

This package imports Leslie Lamport's exhaustive topology-checking variant of the spanning-tree protocol. Unlike the fixed-graph model, the edge relation is an initial-state variable ranging over every graph on the configured nodes.

## Why selected

It is a genuine semantic variant that quantifies over topology rather than changing wording. That exposes topology-sensitive mistakes and exercises the coordination category without duplicating a fixed graph instance.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package preserves the official root, exhaustive configuration,
explanatory files, dependency closure, and license byte-for-byte. The pinned
four-node exhaustive configuration passes TLA+ Tools 1.7.4 with 3,984
distinct states. Package status is `prompt_ready`.

**References.**

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.tla)
- [Immutable upstream exhaustive configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest4Nodes.cfg)
- [Immutable upstream explanatory document](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.pdf)
- [Pinned official Examples family](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree)
