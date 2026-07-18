# Token-ring mutual exclusion

## Summary

Processes circulate a unique token, request critical-section entry, enter only
while holding the token, and later release or pass it. The state exposes both
local control phases and token ownership.

## Why selected

Token-ring exclusion is a compact distributed-concurrency anchor with both a
nontrivial safety invariant and meaningful progress. It tests whether an agent
can translate prose about ownership and enabledness into a precise transition
system without requiring a large protocol vocabulary.

## Key semantic discriminators

Only a waiting token holder may enter; at most one process may be critical;
the token remains unique; passing is restricted to the intended phase; and
fairness must support eventual progress. Models that conflate requesting,
entry, exit, and token transfer fail hidden traces.

## Provenance

This task is a newly authored CC BY 4.0 development fixture in the standard
token-ring mutual-exclusion lineage. Its oracle and test evidence are original
benchmark code released under Apache-2.0.

## References

- [Dijkstra, Self-stabilizing Systems in Spite of Distributed Control](https://doi.org/10.1145/361179.361202)
