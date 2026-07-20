# Spanning Tree over All Finite Topologies

## What it is

This package imports Leslie Lamport's exhaustive topology-checking variant of the spanning-tree protocol. Unlike the fixed-graph model, the edge relation is an initial-state variable ranging over every graph on the configured nodes.

## Why it is chosen

It is a genuine semantic variant that quantifies over topology rather than changing wording. That exposes topology-sensitive mistakes and exercises the coordination category without duplicating a fixed graph instance.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.tla)
- [Immutable upstream exhaustive configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest4Nodes.cfg)
- [Immutable upstream explanatory document](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.pdf)
- [Pinned official Examples family](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree)

## Artifact and prompt status

The package preserves the official root, exhaustive configuration, explanatory files, dependency closure, and license byte-for-byte. The pinned four-node exhaustive configuration passes TLA+ Tools 1.7.4 with 3,984 distinct states, so package status is `smoke_validated`; no complete NL reconstruction prompt is claimed yet.
