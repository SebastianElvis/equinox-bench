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

Expose constant `N`; variables `msgs`, `pc`, `initiator`, `state`; `Init`,
`Next`, `Spec`, `TypeOK`, `Correctness`, `Liveness`. The Apalache wrapper must
also expose its concrete `NVal`, identity sequence, and annotated instance
operators.

## Deliverables

Write executable `Solution.tla` compatible with the finite instance.

## Provenance

Grounded in the pinned [algorithm](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/ChangRoberts.tla)
and [Apalache instance](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/APChangRoberts.tla).
