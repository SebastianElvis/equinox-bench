# Natural-language formalization task

Write an executable TLA+ specification of a leader-election protocol
on a unidirectional ring.

## Model

The ring contains `N` nodes numbered from 1 through `N`.
The successor of the last node is the first node.
The successor of each other node is the next node in the ring.

Each node has a unique natural-number identifier equal to its
position in the ring. Define `Id` as the function that maps each
node to its identifier.

Any subset of nodes may initiate the election, including the empty
subset.

## State

Maintain the following observable state.

- `msgs` maps each node to a set of incoming identifiers.
- `pc` maps each node to its control location.
- `initiator` maps each node to a Boolean that indicates whether
  it initiates the election.
- `state` maps each node to its election status.

Initially, all incoming message sets are empty.
Each node independently chooses whether to initiate the election.
An initiator starts in state `"cand"`.
A non-initiator starts in state `"lost"`.
Every node starts at control location `"n0"`.

The initiator assignment remains unchanged throughout the execution.

## Communication

Messages travel in one direction around the ring.
Every send adds an identifier to the incoming message set
of the sender's successor.

Messages are unordered, and duplicate identifiers collapse.
A node may select any one pending identifier when handling
an incoming message.

## Transitions

Each step selects one node and executes one enabled action.

### Initial send

`Start(n)` is enabled when node `n` is at control location `"n0"`.

An initiator adds its own identifier to the incoming message set
of its successor. A non-initiator sends nothing.

In both cases, the node moves to control location `"n1"`.
This action does not change the election status of any node.

### Message handling

`Handle(n)` is enabled when node `n` is at control location `"n1"`
and its incoming message set is nonempty.

The node nondeterministically selects one identifier from its
incoming message set and removes it.

Apply the following rules in the same atomic step.

- A node in state `"lost"` forwards the identifier to its successor.
- Otherwise, if the received identifier is smaller than the node's
  own identifier, the node changes its state to `"lost"` and
  forwards the received identifier to its successor.
- Otherwise, if the received identifier is larger than the node's
  own identifier, the node discards it.
- Otherwise, the node discards the identifier and changes its state
  to `"won"`.

The node remains at control location `"n1"`.

Each action leaves all state components unchanged except for the
updates described above. Messages do not disappear except through
the specified receive action.

## Faults

Nodes do not fail. The ring membership and identifiers do
not change.

## Fairness

`Spec` permits stuttering and requires weak fairness for the
combined step relation of each individual node.

Do not require strong fairness or fairness for individual messages.

## Properties

`TypeOK` checks the domains of all observable variables.
Each incoming message set contains only node identifiers.
The control locations are `"n0"`, `"n1"`, and `"Done"`.
The election states are `"cand"`, `"lost"`, and `"won"`.
No transition enters `"Done"`.

`Safety` requires that every winner is an initiator with the smallest
identifier among all initiators. If a node wins, every other node
must be in state `"lost"`.

`Liveness` requires that if at least one node is initially a
candidate, some node eventually wins.

Do not require a winner when no node initiates the election.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `msgs`, `pc`, `initiator`, `state`
- Actions: `Start(n)`, `Handle(n)`
- Operators: `Id`, `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
You may introduce helpers and auxiliary state.
Preserve the required observable state and transition behavior.

Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and any
required local helper files.