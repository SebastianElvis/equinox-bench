# Scored task 001: curator rationale

## Summary

This task asks an agent to reconstruct a bounded executable model of tagged
era reservation, published slow-path helping, helper handoff, retirement, and
ordered safe reclamation.

## Why selected

The algorithm combines a bounded fast path with a collaborative slow path and
uses two different helper reservations whose write order must match a
two-stage cleanup scan. Many locally plausible specifications execute and
even complete operations while admitting use-after-reclaim or stale-cycle
completion. The task therefore tests behavioral formalization rather than
surface syntax.

## Key semantic discriminators

- Era advance is ordered after completion of every visible pending request.
- Slow-cycle tags prevent delayed help from completing a later request.
- A helper reserves the parent before dereferencing and uses a separate
  handoff reservation for the returned object.
- Cleanup checks normal reservations, parent guards, counter snapshots,
  handoff guards, and normal reservations again in the required order.
- Protection conflicts use the inclusive object lifespan.
- Fairness applies to begun internal work, not to new external operations.

## Provenance

The source paper is Nikolaev and Ravindran,
[“Universal Wait-Free Memory Reclamation”](https://arxiv.org/abs/2001.01999),
published at PPoPP 2020. The implementation artifact is
[`rusnikola/wfe`](https://github.com/rusnikola/wfe), pinned at commit
[`936c332e7eb7feb5cc751d5966a1f67e8089d331`](https://github.com/rusnikola/wfe/tree/936c332e7eb7feb5cc751d5966a1f67e8089d331).
The primary implementation is the pinned
[`WFETracker.hpp`](https://raw.githubusercontent.com/rusnikola/wfe/936c332e7eb7feb5cc751d5966a1f67e8089d331/benchmark/src/trackers/WFETracker.hpp).

The repository has no root license file. `WFETracker.hpp` contains a complete
BSD-2-Clause grant for the WFE changes and retains an Apache-2.0 notice for
inherited hazard-era code. Redistribution is deliberately limited to pinned
files carrying those notices; no repository-wide license is inferred.

## Scope fidelity

The oracle is a faithful finite abstraction, not a line-by-line C++ memory
model. It keeps a fresh current-operation reservation plus distinct completed
slot eras for concurrently held objects, the two special helper reservations,
tagged results, start/end counters, help-before-advance,
birth/retire intervals, and ordered cleanup. It represents wide CAS and
fetch-and-add atomically under the paper's sequentially consistent pseudocode
model.

V1 excludes address reuse, weak-memory reorderings, allocator failure, crashes,
and the surrounding data structure. Pointer locations are abstracted to a
requested object identity; a helper returns `None` if the identity was retired
before it obtained a stable result. Bounded monotone eras exclude wraparound.
These choices are recorded in the source analysis and do not add a stronger
progress or fault claim.

## References

- Paper: <https://arxiv.org/abs/2001.01999>
- Artifact: <https://github.com/rusnikola/wfe/tree/936c332e7eb7feb5cc751d5966a1f67e8089d331>
- Pinned implementation:
  <https://raw.githubusercontent.com/rusnikola/wfe/936c332e7eb7feb5cc751d5966a1f67e8089d331/benchmark/src/trackers/WFETracker.hpp>
