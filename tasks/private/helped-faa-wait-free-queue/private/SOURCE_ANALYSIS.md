# Source analysis: wait-free fetch-and-add queue

## Metadata

- **Paper:** A Wait-Free Queue as Fast as Fetch-and-Add
- **Authors:** Chaoran Yang and John Mellor-Crummey
- **Venue:** PPoPP 2016
- **DOI:** https://doi.org/10.1145/2851141.2851168
- **Artifact:** https://github.com/chaoran/fast-wait-free-queue
- **Pinned commit:** `d41ec16e5169c864e5fdbe05e1988358bd335fa0`
- **Artifact license:** MIT

## Problem and system model

The paper constructs a linearizable, wait-free multi-producer,
multi-consumer FIFO queue for an asynchronous shared-memory system with a
finite number of static threads. Threads communicate with atomic reads,
writes, compare-and-swap, and fetch-and-add. The proof uses sequential
consistency; the implementation inserts architecture-specific atomic
operations and fences for weaker machines. Threads do not fail in the
wait-freedom argument. The authors explicitly note that an indefinitely
suspended or failed thread can cause unbounded leakage in their reclamation
scheme.

## Construction

The conceptual queue is an infinite array with monotone enqueue and dequeue
indices. Enqueue obtains a position with fetch-and-add and attempts to deposit
a value. Dequeue obtains a position, helps any pending enqueue associated
with the cell, then either claims a value or makes the cell unusable. The
implementation realizes the array as linked fixed-size segments.

Each operation makes a bounded number of fast attempts. A slow enqueue
publishes a request containing its value and failed-ticket identifier.
Contending dequeuers cycle through peers and can reserve cells for pending
enqueue requests. A slow dequeue likewise publishes a request; the requester
and peer dequeuers search candidate cells, announce a candidate, and claim it
for the request. Helpers retain a peer until its pending request completes
and do not revisit that peer until offering help to the others.

The queue also includes a custom segment-reclamation protocol using per-thread
hazard segment identifiers plus forward and reverse scans. This benchmark
does not model allocation or reclamation.

## Stated results

The paper states:

1. **Theorem 4.2:** "The queue presented in Listings 3- 5 is linearizable."
2. **Lemma 4.3:** "Each enqueue operation in Listing 3 completes in a bounded
   number of steps."
3. **Lemma 4.4:** "Each dequeue operation in Listing 4 completes in a bounded
   number of steps."
4. **Lemma 4.5:** "The memory reclamation scheme in Listing 5 completes in a
   bounded number of steps."
5. **Theorem 4.6:** "The queue implementation presented in Listings 3- 5 is
   wait-free."

The linearizability proof defines a logical queue containing only cells that
receive values and a monotone mapping from logical positions to physical
cells. Enqueues are linearized when the enqueue frontier moves past the
chosen cell. Dequeues are linearized after the matching enqueue and after the
dequeue frontier moves past the cell. An empty dequeue is linearized at the
read proving that the enqueue frontier has not reached the inspected cell.

The progress proof bounds fast attempts by `PATIENCE`. On the slow path,
cyclic helping ensures all peers eventually help a pending request. The paper
derives finite worst-case bounds in the number of threads for enqueue and
dequeue helping.

## Benchmark mapping

The benchmark retains the two frontiers, value/unusable cell states, bounded
fast attempts, published per-thread requests, helper ownership, request
installation, helper completion, empty evidence, FIFO prefix settlement, and
weak-fair progress obligations.

The bounded model abstracts cyclic peer traversal into nondeterministic helper
claiming plus weak fairness. It collapses segment traversal and request-word
encodings into explicit phases. It excludes memory reclamation, weak-memory
fences, allocation, and performance claims. These choices make the state
machine finite while retaining the safety and progress distinctions most
likely to expose incorrect NL formalization.

## Risks and review questions

- The benchmark is a source-derived abstraction rather than the paper's C
  program or pseudocode verbatim.
- Weak fairness is used to represent the paper's bounded helping argument; an
  independent reviewer should confirm that each selected fairness obligation
  corresponds to a source progress dependency.
- The single-operation-per-thread bound removes request generations and ABA
  on reused request records.
- Reclamation is intentionally out of scope and must not be inferred from a
  passing result.
