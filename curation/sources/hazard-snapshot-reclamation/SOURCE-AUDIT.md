# Snapshot-based hazard reclamation: source and rights audit

## Primary reference

- Maged M. Michael, “Hazard Pointers: Safe Memory Reclamation for Lock-Free
  Objects,” *IEEE Transactions on Parallel and Distributed Systems* 15(6),
  2004: <https://doi.org/10.1109/TPDS.2004.8>.

The paper supplies the algorithmic lineage: a reader publishes a pointer in a
hazard slot and validates it, while a remover defers reclamation until a scan
finds the retired node unprotected.

## Relationship to the reference

This task is a newly authored finite abstraction. It does not copy the paper's
pseudocode, prose, implementation, or experimental artifact. In particular,
the benchmark exposes a deliberately small single-head protocol, makes scan
snapshots explicit state, permanently frees nodes, and excludes node reuse.
These choices make ordering and reclamation mistakes distinguishable by
bounded traces without claiming to model the paper's complete lock-free object
or implementation-level memory ordering.

The task therefore counts as a new-oracle, paper-lineage task. It must not be
reported as artifact-backed or as an exact formalization supplied by Michael.

## Why selected

Safe memory reclamation is a central concurrent-programming problem and is
poorly represented by elementary mutex or queue benchmarks. This task requires
an agent to formalize a non-atomic read/publish/validate sequence, distinguish
publication from dereference, represent a fixed scan snapshot, and state both
memory safety and conditional progress. Plausible local changes produce
realistic near-miss protocols, making it suitable for a hard private task.

## Semantic audit

- `Null` is distinct from `Node` and is not the string `"Null"`.
- Read and publication are separate atomic steps.
- Late publication is permitted even if the observed node was already freed;
  validation must fail before use.
- Successful validation requires the current head to equal the observation.
- Retry and finish-use clear both observation and protection.
- Retirement atomically clears the head and records the removed node.
- A scan snapshots current non-null hazards once.
- Reclamation consults that stable snapshot rather than current hazard slots.
- Scan completion cannot skip an eligible node and repeats if a snapshot still
  protected an unreclaimed retiree.
- Begin-scan, reclaim, and finish-scan carry the published weak-fairness
  obligations.

## Rights

The prompt and rationale are newly authored and released under CC BY 4.0. The
oracle, PlusCal realization, traces, mutants, and curation evidence are newly
authored under Apache-2.0. The cited paper remains under its publisher's
copyright and is linked rather than redistributed as task material.

## Disposition

Selected for the private pilot as a hard memory-reclamation task. Networkless
Docker verification is complete; independent expert review remains pending.
