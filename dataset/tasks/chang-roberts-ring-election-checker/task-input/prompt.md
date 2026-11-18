# Natural-language formalization task

## Model

Model a nonempty unidirectional ring of `N` nodes. Node positions are numbered
from 1 through `N`; the successor of the last position is position 1. The
checker assigns each node the identity equal to its position. Any subset of
nodes may initiate the election.

## State

`V1` maps each node position to a Boolean that says whether the node is an
initiator. `V4` maps each node position to its election state: `"cand"`
(candidate), `"lost"`, or `"won"`. `V3` maps each node position to its control
location: `"n0"` before the initial send step and `"n1"` after it. `V2` maps
each node position to its set of waiting identity messages. Initially every
inbox is empty, initiators are candidates, non-initiators have lost, and every
node is at its initial send location.

## Communication

Messages carry one node identity and move only to the successor in the ring.
An inbox is a set: duplicate copies of the same identity are not distinguished.
A receive step nondeterministically selects one identity currently in the
receiver's inbox.

## Transitions

Each initiator first sends its own identity to its successor; a non-initiator's
initial step sends nothing. Thereafter a node repeatedly consumes one pending
identity.

- A node that has already lost forwards every consumed identity.
- A candidate that receives an identity smaller than its own becomes lost and
  forwards that identity.
- A candidate that receives a larger identity discards it.
- A candidate that receives its own identity discards it and becomes the
  winner.

Every transition changes only the selected node and the inboxes mentioned
above. Stuttering is allowed by the behavior specification.

## Faults

There are no process, channel, or Byzantine faults. Identities are unique.

## Fairness

Require weak fairness for each node's combined initial-send/receive action.

## Properties

`O7` states the domains of all observable variables. `O1` requires
that a winner is an initiator with the smallest identity among all initiators,
and that every other node has lost. `O3` requires that if at least one
candidate exists, eventually some node wins.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1`, `A2(self)`, `A3(self)`, `A4(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8(n)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.
