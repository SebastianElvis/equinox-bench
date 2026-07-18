# Protocol fact sheet

## Scope

This task models the safety core of Simplified HotStuff as a shared certified
block tree. It is an artifact-backed finite abstraction, not a model of
network delivery, leader election, view synchronization, or the pacemaker.

## Participants and faults

- The replica set is the disjoint union of `Correct` and `Faulty`.
- Correct replicas obey the monotone-round and lock-compatible voting guards.
- Faulty replicas may vote for any proposed block, including equivocation and
  decreasing-round votes.
- Authentication is abstracted by each block's set of replica identities:
  one identity contributes at most one signature to a block.

## State and transitions

- A block identity is unused at round `-1`; genesis begins certified at round
  zero.
- `Propose` consumes an unused identity, attaches it to a certified parent,
  and gives it a strictly greater bounded round.
- `Vote` accumulates a signature, records the signer's latest vote round, and
  moves its lock to a strictly newer grandparent when applicable.
- A declared quorum signature set certifies a block.
- A certified two-link chain commits its first block.

## Properties

The authoritative property is branch safety: any two committed blocks are
ancestor-comparable. Supporting hidden invariants cover parent certification,
strict parent-round growth, correct-vote provenance, maximum-vote monotonicity,
and lock ancestry. There is no liveness property because the selected artifact
omits the pacemaker and proposal restrictions needed to state one faithfully.

## Finite abstraction

The public scopes use three correct replicas, zero or one faulty replica, four
block identities, explicit intersecting quorum families, rounds through three
or four, and a four-block proposal bound. These bounds make TLC exhaustive
without changing an enabled transition inside the retained finite domain.

## Source checks

The oracle was independently implemented from the pinned TLA+ artifact and
paper, then checked under all three scopes. The original artifact imports
TLAPS proof-library modules that are not shipped in the stable TLC tools jar;
its direct SANY admission therefore requires a TLAPS installation. This does
not affect the benchmark oracle, which uses only stable standard modules.
