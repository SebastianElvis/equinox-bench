# Source analysis: Balanced Allocations over Efficient Queues

## Metadata

- Authors: Kåre von Geijer, Philippas Tsigas, Elias Johansson, Sebastian
  Hermansson
- Venue: PPoPP 2025
- Publication DOI: https://doi.org/10.1145/3710848.3710892
- Artifact DOI: https://doi.org/10.5281/zenodo.14591707

## Problem and construction

The paper seeks a relaxed FIFO that scales by distributing operations over
strict component queues without making relaxation grow with the total queue
length. Its d-CBO construction samples `d` components, sends enqueues to a
minimum enqueue-count sample, and sends dequeues to a minimum dequeue-count
sample. A sampled empty component triggers a versioned double collect.

The sub-queue interface assumes linearizable, lock-free enqueue/dequeue
operations; enqueue and dequeue counters; and an enqueue version that changes
for each tail item and cannot change indefinitely without enqueue progress.
The benchmark instantiates this interface with exact counters and atomic
strict component queues.

## Source results relevant to scope

The paper states:

> “Theorem 4.6. A d-CBO queue w.h.p. has rank errors of
> O(n log log n / log d), in executions with non-overlapping operations.”

> “Theorem 4.7. Items in a d-CBO queue w.h.p. have delays of
> O(n log log n / log d), in executions with non-overlapping operations.”

> “Theorem 4.8. The d-CBO queue is linearizable with respect to the semantics
> of a concurrent pool.”

> “Theorem 4.9. A d-CBO queue is lock-free.”

The benchmark uses the operational construction and exact rank definition. It
does not score the asymptotic or probabilistic claims and does not treat pool
linearizability as strict FIFO linearizability.

## Model and assumptions

- Shared-memory concurrent object, not a message-passing protocol.
- Atomic top-level abstraction over linearizable component operations.
- Random samples in the source become nondeterministic action parameters.
- No adversarial corruption, cryptography, network, or trusted setup.
- Progress in the paper depends on lock-free sub-queues and a finite-change
  enqueue-version condition; progress is excluded from the finite task.

## Risks and benchmark relevance

The paper's rank guarantee is probabilistic and limited to non-overlapping
operations, while its experiments cover concurrent executions. Turning that
claim into a universal invariant would be unsound. The benchmark instead tests
legal positive-rank behavior, exact operation-count selection, and the empty
linearization boundary. Those are high-relevance formalization targets and
avoid performance reproduction.
