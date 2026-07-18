# ABD read-repair atomic register

## Summary

This task asks an agent to reconstruct a bounded single-writer/multi-reader
ABD-style atomic register from prose. Clients first collect a strict-majority
query, then propagate a selected timestamp/value pair to a strict majority.
Reads perform the same propagation phase as writes, so a read repairs lagging
replicas before it returns. Replica state survives crash and recovery.

## Why selected

ABD is a foundational bridge between shared-memory semantics and asynchronous
message-passing protocols. The task is small enough for exhaustive TLC
exploration yet requires several nonlocal ideas: quorum intersection,
monotonic persistent timestamps, frozen query responses, a write timestamp
strictly above the observed maximum, and read-back before completion.

## Key semantic discriminators

Plausible near misses often omit read repair, count half of an even replica set
as a quorum, use live replica state instead of the collected response, allow a
stale propagation to overwrite a newer replica, acknowledge a crashed
replica, or erase state across recovery. Those models parse and execute but
admit different projected traces. Conditional progress also depends on a
stable available majority and fairness for every protocol phase.

## Provenance

The operational lineage is the Attiya–Bar-Noy–Dolev atomic-register
construction. This benchmark prompt and independently written finite oracle
are new CC BY 4.0 / Apache-2.0 material; no source prose or source code is
redistributed. Names are generic and the private task title can be anonymized
for scored deployment.

## References

- Attiya, Bar-Noy, and Dolev, “Sharing Memory Robustly in Message-Passing
  Systems,” *Journal of the ACM* 42(1), 1995:
  [DOI 10.1145/200836.200869](https://doi.org/10.1145/200836.200869)
- [DBLP publication record](https://dblp.org/rec/journals/jacm/AttiyaBD95)
