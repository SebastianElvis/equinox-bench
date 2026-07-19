# Transferable-token mutual exclusion (complete-graph abstraction)

## Summary

Processes circulate a unique token, request critical-section entry, enter only
while holding the token, and later release or pass it. The state exposes both
local control phases and token ownership.

## Why selected

Transferable-token exclusion is a compact distributed-concurrency anchor with
both a nontrivial safety invariant and meaningful progress. It tests whether
an agent can translate prose about ownership and enabledness into a precise
transition system without requiring a large protocol vocabulary. Its transfer
relation is a complete graph, not a fixed-successor ring.

## Key semantic discriminators

Only a waiting token holder may enter; at most one process may be critical;
the token remains unique; passing is restricted to the intended phase; and
fairness must support eventual progress. Models that conflate requesting,
entry, exit, and token transfer fail hidden traces.

## Provenance

This task is a newly authored CC BY 4.0 development fixture inspired by the
token-ring mutual-exclusion literature. Its oracle and test evidence are
original benchmark code released under Apache-2.0.

It is intentionally an expert-designed finite abstraction, not a transcription
of a particular paper or artifact. Martin's report supplies the closest direct
lineage: processes communicate in a ring and mutual exclusion relies on a
unique circulating privilege. This benchmark retains the unique token,
request, critical-section, and release concepts, but abstracts away channels,
servers, probes, and a fixed successor relation. In particular, `Pass(p)` may
choose any different process as the next holder. The task ID is retained for
compatibility, but “ring” describes its source lineage rather than an exact
topology in the executable model.

Dijkstra's self-stabilizing ring is background context only. The benchmark
does not model Dijkstra's stabilization rules or claim self-stabilization.
This distinction is material and is recorded in the curator source audit.

## References

- [Martin, Distributed Mutual Exclusion on a Ring of Processes](https://doi.org/10.7907/t0t4e-aq296)
- [Dijkstra, Self-stabilizing Systems in Spite of Distributed Control](https://doi.org/10.1145/361179.361202)
