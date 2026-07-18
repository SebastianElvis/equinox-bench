# Certified branch locking

## Model

Model a fixed permissioned set of replicas split into the disjoint finite sets
`Correct` and `Faulty`. Their union is the replica set. `Block` is a finite
set of opaque block identities and `Genesis` is its distinguished root.
`MaxRound` bounds nonnegative proposal rounds. `MaxProposed` bounds the number
of block identities whose proposal round is not `-1`, including genesis.

`Quorums` is an explicitly supplied set of replica subsets. Every declared
quorum is contained in the replica set, the whole replica set is a quorum,
supersets of declared quorums are declared quorums, and every two declared
quorums intersect in at least one correct replica. These are model
assumptions, not transitions.

## State

Expose exactly these observable variables:

- `round`: a total function from `Block` to `-1..MaxRound`. Round `-1` means
  that an identity has not been proposed.
- `parent`: a total function from `Block` to `Block`.
- `votes`: a total function from `Block` to subsets of `Correct \cup Faulty`.
  It records accumulated replica signatures; duplicate signatures have no
  additional effect.
- `locked`: a total function from replicas to `Block`.
- `maxVoted`: a total function from replicas to `0..MaxRound`.

An identity is proposed exactly when its round is not `-1`. A proposed block
is certified exactly when its signature set belongs to `Quorums`.

## Initial state

Initially genesis has round zero, points to itself, and has signatures from
every replica. Every other block has round `-1`, points to itself, and has no
signatures. Every replica is locked on genesis and has `maxVoted` equal to
zero.

## Transitions

Expose these parameterized actions with the exact signatures below.

### `Propose(block, parentBlock, newRound)`

The action is enabled only when:

- `block` and `parentBlock` are block identities;
- `block` is unused;
- `parentBlock` is certified;
- `newRound` is in `1..MaxRound` and strictly greater than the parent's
  round; and
- fewer than `MaxProposed` identities are currently proposed.

It assigns `newRound` and `parentBlock` to the new block and changes no other
observable component.

### `Vote(replica, block)`

The action is enabled only when `replica` is a replica and `block` is
proposed. A faulty replica has no further voting guard. A correct replica may
vote only when the block round is strictly greater than its `maxVoted` value
and the round of its current locked block is no greater than the round of the
proposed block's parent.

The action adds the replica to the block's signature set and sets that
replica's `maxVoted` to the block round. If the proposed block's grandparent
has a strictly greater round than the replica's current locked block, the
action moves that replica's lock to the grandparent; otherwise its lock is
unchanged. All other state is unchanged.

## Safety

Define ancestry reflexively by following parent pointers a finite number of
times. A block starts a committed two-link chain when some certified block
has it as grandparent and the rounds across both links increase by at most
one per link. `Safety` requires every pair of committed blocks to be
ancestor-comparable.

## Observable interface and deliverables

Provide `Solution.tla` with module name `Solution`, plus a valid
`Solution.cfg` and `submission.json`. Define the exact variables and actions
above, and the operators `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, and
`StateConstraint`. `Next` existentially selects either required action.
`Spec` permits stuttering. `StateConstraint` enforces the proposal bound.
Auxiliary state and helper operators are permitted, but the observable names,
types, and action signatures may not change.

This task has no liveness requirement. Do not add fairness assumptions that
exclude legal safety-core behaviors.
