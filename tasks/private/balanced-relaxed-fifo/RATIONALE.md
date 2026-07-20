# Balanced operation-count relaxed FIFO

## Summary

This task is a bounded state-machine reconstruction of the operation-based
two-choice queue and its empty-detection boundary from *Balanced Allocations
over Efficient Queues: A Fast Relaxed FIFO Queue*. Enqueues choose a sampled
component with the lowest enqueue count; dequeues choose one with the lowest
dequeue count. A sampled empty component does not justify returning empty:
the model must scan all components and validate their enqueue versions.

The task records the exact FIFO rank of every removed item. Rank is semantic
evidence, not a strict-FIFO guard: a positive rank can be legal when a newer
item is removed from one component while an older item remains in another.

## Why selected

This is semantically different from an ordinary FIFO exercise. A correct
submission must simultaneously preserve:

- two independent operation-count load balancers rather than queue lengths;
- nondeterministic sampled ties rather than a fixed component choice;
- strict FIFO only inside each component;
- global rank accounting that permits legal out-of-order removal; and
- two-pass version validation before an empty return.

## Key semantic discriminators

These rules distinguish plausible but wrong models that impose strict FIFO,
choose by component length, choose dequeues by enqueue count, return empty
after one sampled miss, omit validation restarts, or record an inexact
older-live count.

## Provenance

This is a newly authored executable oracle grounded in the source's d-CBO
algorithm and exact rank definition. It is not a transcription of artifact
source code.

## Scope boundary

The source proves probabilistic asymptotic rank and delay bounds for
non-overlapping operations and separately establishes pool linearizability and
lock-freedom under a sub-queue interface. This benchmark does **not** claim to
reproduce the probability distribution, asymptotic theorem, C implementation,
memory reclamation, or weak-memory behavior. It turns sampling into explicit
nondeterminism and checks exact legal transitions and rank observations in a
finite scope. The double collect retains the enqueue race that is essential to
empty linearizability.

The source recommends a randomized fallback-scan start to reduce bias. This
task deliberately defines a paper-derived deterministic-scan variant that
starts both passes at numeric component zero. This specialization preserves
the versioned empty-linearization boundary but narrows fallback return order;
the task does not claim to admit every randomized d-CBO scan order.

## References

- Kåre von Geijer, Philippas Tsigas, Elias Johansson, and Sebastian
  Hermansson, “Balanced Allocations over Efficient Queues: A Fast Relaxed FIFO
  Queue,” PPoPP 2025:
  [DOI](https://doi.org/10.1145/3710848.3710892) and
  [author-hosted paper](https://karevongeijer.com/research/balanced-allocations-over-efficient-queues.pdf).
- The evaluated artifact and compact simulation bundle are archived at
  [Zenodo 14591707](https://doi.org/10.5281/zenodo.14591707).

## Licensing

The benchmark prompt, oracle, hidden witnesses, and mutants are newly authored
under CC BY 4.0. The paper is used as a cited research source under its printed
ACM copying notice. No paper text or artifact source is copied into the task.
The artifact is GPL-2.0-only and is not redistributed by this package.

Before scored delivery, the service must replace the descriptive task and
lineage identifiers with opaque IDs and expose only the redacted prompt and
generic submission paths. Private provenance, rationale, source analysis,
oracle, checks, witnesses, mutants, and descriptive repository paths must not
enter the agent sandbox or trajectory.
