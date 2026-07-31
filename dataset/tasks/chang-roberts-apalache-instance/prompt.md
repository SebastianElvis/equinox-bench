# Natural-language formalization task

## Model

Model a nonempty unidirectional ring of `N` positions with distinct natural
identities. Any subset may initiate election; the smallest initiating identity
must win.

## State

Expose set inboxes `msgs`, per-node `pc`, Boolean `initiator`, and election
`state` in candidate/lost/won. Initial inboxes are empty; initiators are
candidates and other nodes lost.

## Communication

Identity messages move to the successor and inboxes are sets.

## Transitions

Initiators first send themselves. A lost node forwards received identities.
A candidate forwards smaller identities and loses, discards larger ones, and
wins on receiving itself.

## Faults

No faults; identities are unique.

## Fairness

Require per-node weak fairness as in the source `Spec`.

## Properties

`TypeOK`, `Correctness`, and `Liveness` retain source meanings.

## Observable Interface

Expose exactly:

- Constants: `N`, `Id`
- Variables: `msgs`, `pc`, `initiator`, `state`
- Operators: `NVal`, `IdVal`, `Init`, `Next`, `Spec`, `TypeOK`,
  `Correctness`, `Liveness`

## Deliverables

Write executable `Solution.tla` compatible with the finite instance.
