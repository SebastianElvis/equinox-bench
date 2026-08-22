# Chang–Roberts election on a unidirectional ring

Write an executable TLA+ specification of this ring-election
protocol.

## Model

`N` is a positive natural number. Nodes are exactly `1..N` in one directed
ring. The successor of `N` is `1`. Every other node's successor is `n+1`.
`Id` maps each node to its node number.

## State

Each node nondeterministically starts either as an initiator (`cand`) or a
non-initiator (`lost`). `initiator` never changes.

The exact state string literals are:

- `pc[n]` is `"n0"`, `"n1"`, or `"Done"`;
- `state[n]` is `"cand"`, `"lost"`, or `"won"`.

## Communication

Incoming channels are unordered sets. `msgs[n]` contains identifiers waiting
at node `n`, so duplicate copies of the same identifier at one node collapse.

## Transitions

`n0(self)` executes once. An initiator adds its own identifier to its
successor's incoming set. A non-initiator sends nothing. The action then moves
to `"n1"`.

`n1(self)` selects an identifier in `msgs[self]` and removes it.

- A node already in `"lost"` forwards the identifier to its successor.
- A candidate receiving `id < Id[n]` becomes `"lost"` and forwards `id`.
- A candidate receiving `id > Id[n]` discards it.
- A candidate receiving its own identifier discards it and becomes `"won"`.

The receive control location loops. `node(self)` selects `n0(self)` or
`n1(self)`. `Next` selects one node action or `Terminating`. The terminating
action stutters only when all control locations are `"Done"`.

## Faults

Nodes do not fail. Channels do not lose messages. Membership and identifiers
do not change.

## Fairness

`Spec` is stuttering-closed and weakly fair for each individual node's whole
step relation (`Start(n)` or some enabled `Handle(n,id)`). Do not add strong
fairness.

## Properties

`TypeOK` checks the state types. `Correctness` states that any winner is an
initiator with the smallest identifier among all initiators, while every
other node is lost. There is at most one winner.

The liveness claim is conditional. If at least one node starts as a candidate,
eventually some node wins. Do not claim progress without an initiator.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `initiator`, `msgs`, `pc`, `state`
- Actions: `Terminating`, `n0(self)`, `n1(self)`, `node(self)`
- Operators: `Correctness`, `Id`, `Init`, `Liveness`, `Next`, `Node`, `ProcSet`, `Spec`, `Termination`, `TypeOK`, `succ(n)`

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and optional local
helpers. Use direct TLA+.
