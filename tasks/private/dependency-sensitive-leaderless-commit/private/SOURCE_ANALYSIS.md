# Paper analysis: There Is More Consensus in Egalitarian Parliaments

## Metadata

- Authors: Iulian Moraru, David G. Andersen, Michael Kaminsky
- Venue/year: SOSP 2013
- DOI: 10.1145/2517349.2517350
- Paper: https://www.cs.cmu.edu/~dga/papers/epaxos-sosp2013.pdf
- Formal artifact: `efficient/epaxos@791b115669fca472d3136f6a2eda46c00b3f8251`

## Problem statement

The paper removes the stable-leader bottleneck from state-machine replication
while retaining majority availability and fast wide-area commitment. Each
replica owns instances, and interfering commands acquire dependency and
sequence attributes that determine execution order.

## System model

- Communication: asynchronous point-to-point messages.
- Faults: non-Byzantine stop responding; fewer than half may be faulty.
- Replication: `N = 2F + 1`.
- Setup and cryptography: none.
- Composition: standalone replicated state machine.
- Liveness premise: a responsive majority and messages that eventually arrive
  before repeated timeout/retry.

## Construction overview

Phase 1 sends a command and initial dependency/sequence attributes to a fast
quorum. Identical updated replies commit on the fast path. Differing replies
are merged and passed through a majority Paxos-Accept phase. Explicit Prepare
recovers an unfinished owner instance under a higher ballot. Commitment and
dependency-graph execution are distinct.

## Key results

The paper states nontriviality, stability, same-instance consistency,
execution consistency for interfering commands, execution linearizability,
and high-probability liveness under its failure and delivery assumptions. The
upstream TLA+ theorem checks `TypeOK`, `Nontriviality`, `Stability`, and
`Consistency`; it does not attach fairness to `Spec`.

## Proof technique

The safety sketch relies on fast/slow quorum intersection, propagation of
dependency evidence, and classic Paxos safety for accepted tuples. Execution
consistency is argued through dependency graphs and deterministic ordering of
strongly connected components. The responsive-majority bound is used both in
commit and recovery quorums.

## Complexity claims

- Fast path: one replica round trip in the common non-conflicting case.
- Slow path: one additional round trip.
- Per-command message complexity is linear in replica count.

## Strengths

- Major: leaderless load distribution and explicit fast/slow protocol split.
- Major: paper, implementation, and executable TLA+ artifact are colocated.
- Minor: formal source exposes concrete mutation points for dependency,
  sequence, quorum, ballot, and recovery errors.

## Weaknesses and red flags

- Major: later work reports a correctness problem in the original
  specification and implementation's recovery logic.
- Major: the TLA+ artifact has no fairness in `Spec`, so its stated liveness is
  not itself model checked.
- Minor: exhaustive checking of the full instance space is intractable; this
  benchmark must use an explicit finite slice.

## Relevance

- Formalization: directly supplies the operational NL-to-TLA+ task lineage.
- Solution technique: provides fast/slow quorum and prepare-recovery phases.
- Negative result: the later recovery critique motivates hidden distinguishing
  traces instead of trusting source similarity.
