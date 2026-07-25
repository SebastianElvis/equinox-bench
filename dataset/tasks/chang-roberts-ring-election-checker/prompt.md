# Natural-language formalization task

## Model

Model a nonempty unidirectional ring of `N` nodes. Node positions are numbered
from 1 through `N`; the successor of the last position is position 1. The
checker assigns each node a distinct natural-number identity. Any subset of
nodes may initiate the election.

## State

For every node, record whether it is an initiator and an election state from
candidate, lost, or won. Record a control location for each node and a set of
identity messages waiting at each node. Initially every inbox is empty,
initiators are candidates, non-initiators have lost, and every node is at its
initial send location.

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

`TypeOK` states the domains of all observable variables. `Correctness` requires
that a winner is an initiator with the smallest identity among all initiators,
and that every other node has lost. `Liveness` requires that if at least one
candidate exists, eventually some node wins.

## Observable Interface

Expose the following names exactly:

- Constant: `N`
- Variables: `msgs`, `pc`, `initiator`, `state`
- Required operators: `Init`, `Next`, `Spec`, `TypeOK`, `Correctness`,
  `Liveness`

The checker supplies the identity sequence as the one-to-one sequence
from 1 through N; it need not be exposed as a constant by the solution.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the algorithm description and comments in the pinned
[Chang-Roberts module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/ChangRoberts.tla)
and its
[README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/README.md).
