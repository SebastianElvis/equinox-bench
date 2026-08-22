# Natural-language formalization task

## Model

Model a nonempty unidirectional ring of `N` positions with distinct natural
identities. Any subset may initiate election; the smallest initiating identity
must win.

## State

`V2` maps each node to a set inbox. `V3` maps each node to control label
`n0`, `n1`, or `Done`. `V1` selects initiators. `V4` maps each node to
`cand`, `lost`, or `won`. Initially, inboxes are empty, all control labels
are `n0`, initiators are candidates, and other nodes have lost.

## Communication

Identity messages move to the successor and inboxes are sets.

## Transitions

`A2(self)` performs a node's initial send and advances its control label.
`A3(self)` receives one identity. A lost node forwards it. A candidate
forwards a smaller identity and loses, discards a larger identity, and wins
on its own identity. `A4(self)` combines these two actions. `A1` leaves all
state unchanged when every control label is `Done`. `Next` chooses `A4` for
one node or chooses `A1`.

## Faults

No faults; identities are unique.

## Fairness

Require per-node weak fairness as in the source `Spec`.

## Properties

`O8` checks the types of all state. `O1` says that a winner is an initiator,
all other nodes have lost, and every other initiator has a larger identity.
`O3` says that the presence of a candidate leads to a winner. `O7` requires
all control labels eventually to become `Done`.

`O2` is `<<3, 1, 2>>`, and `O4` is `3`. `O5` is `1..N`, and `O6` is the
same node set. `O9(n)` returns node `n`'s ring successor.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Id`, `N`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1`, `A2(self)`, `A3(self)`, `A4(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9(n)`, `Spec`

## Deliverables

Write executable `Solution.tla` compatible with the finite instance.
