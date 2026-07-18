# Helped FAA wait-free queue

## Summary

This task asks an agent to formalize a bounded, sequentially consistent
abstraction of the fast-path/slow-path helping protocol in Chaoran Yang and
John Mellor-Crummey's wait-free fetch-and-add queue. Enqueue and dequeue first
reserve infinite-array positions with fetch-and-add. Contention can render a
position unusable or temporarily inconclusive. After bounded fast attempts,
the operation publishes a request that another thread claims, reserves,
installs in a cell, completes, and returns to the requester.

## Key semantic discriminators

The task preserves the source's most important semantic burdens:

- separate monotonically increasing enqueue and dequeue indices;
- permanent unusable-cell markers;
- fast attempts followed by a published slow-path request;
- helpers acting on another thread's request;
- request ownership and cell installation before completion;
- empty-return evidence based on the enqueue frontier;
- FIFO settlement of lower cells before a later value is consumed; and
- per-operation progress under explicit fairness.

The finite model deliberately excludes linked segment allocation and the
paper's custom memory-reclamation protocol. Those mechanisms would dominate
the state space and obscure the helping/linearizability problem selected for
this task. This is therefore a new executable oracle audited against the
artifact, not a claim that the C implementation was mechanically translated.

## Why selected

The protocol is an unusually strong NL-to-TLA+ challenge. A plausible-looking
model can parse and execute while still allowing a skipped cell to be reused,
returning empty across an in-flight enqueue, consuming a later cell before an
earlier one is settled, letting a non-owner helper mutate a request, or
stating insufficient fairness for the slow path. The source proves both
linearizability and wait-freedom, so safety-only formalizations are
substantively incomplete.

This lineage is distinct from the benchmark's existing Michael-Scott queue,
Chase-Lev deque, ring multicast, barriers, locks, and reclamation tasks.

## Provenance

The oracle is newly authored from the paper and pinned authors' artifact. It
is not copied from a public TLA+ specification. The paper remains under its
publisher/author copyright. The benchmark stores it for internal research
review. The artifact's MIT license permits redistribution. The newly authored
prompt and documentation are CC BY 4.0; the oracle and evidence code are
Apache-2.0.

## References

- Paper: Chaoran Yang and John Mellor-Crummey, "A Wait-Free Queue as Fast as
  Fetch-and-Add," PPoPP 2016,
  [DOI 10.1145/2851141.2851168](https://doi.org/10.1145/2851141.2851168).
- Author paper link:
  [wfq-ppopp16.pdf](https://chaoran.me/assets/pdf/wfq-ppopp16.pdf).
- Archived paper copy used here:
  `docs/related-work/2016-yang-mellor-crummey-wait-free-faa-queue.pdf`.
- Authors' implementation artifact:
  [chaoran/fast-wait-free-queue](https://github.com/chaoran/fast-wait-free-queue),
  pinned at commit
  [`d41ec16e5169c864e5fdbe05e1988358bd335fa0`](https://github.com/chaoran/fast-wait-free-queue/tree/d41ec16e5169c864e5fdbe05e1988358bd335fa0).
- Artifact license: MIT; an exact copy is archived as
  `docs/related-work/2016-yang-mellor-crummey-wait-free-faa-queue.LICENSE`.

## Review status

The machine evidence is intended to be followed by independent source/model
review, adjudicator signoff, blind reconstruction, and a lexical leakage
audit. The prompt removes the paper title, author names, implementation
identifiers, and distinctive source-code notation.
