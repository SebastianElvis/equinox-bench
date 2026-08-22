# Natural-language formalization task

## Model

Model a nonempty unidirectional ring of `N` positions with distinct natural
identities. Any subset may initiate election; the smallest initiating identity
must win.

## State

Expose set inboxes `V2`, per-node `V3`, Boolean `V1`, and election
`V4` in candidate/lost/won. Initial inboxes are empty; initiators are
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

`O8` states type correctness. `O1` states that a winner is the initiating node
with the smallest identity. `O3` states that an initiating node eventually
wins when at least one node initiates the election.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Id`, `N`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1`, `A2(self)`, `A3(self)`, `A4(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9(n)`, `Spec`

## Deliverables

Write executable `Solution.tla` compatible with the finite instance.
