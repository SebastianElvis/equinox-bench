# Chang–Roberts election on a unidirectional ring

Write an executable TLA+ specification of this ring-election
protocol.

## Model

`N` is one of `1`, `3`, or `4`. Nodes are exactly `1..N`, arranged in one directed ring;
the successor of `N` is `1`, and every other node's successor is `n+1`.
Natural constants `Id1` through `Id4` supply the finite-scope identifiers.
Define the required operator `Id` as the length-`N` sequence whose first
entries are those constants, so `Id[n]` is node `n`'s identifier. Identifiers
of present nodes are pairwise distinct. The exact configured sequences are
`<<7>>`, `<<3,1,2>>`, and `<<4,1,3,2>>`.

## State

Each node nondeterministically starts either as an initiator (`cand`) or a
non-initiator (`lost`). `initiator` never changes.

The exact observable string literals are:

- `pc[n]` is `"Start"` or `"Receive"`;
- `state[n]` is `"cand"`, `"lost"`, or `"won"`.

## Communication

Incoming channels are unordered sets. `msgs[n]` contains identifiers waiting
at node `n`, so duplicate copies of the same identifier at one node collapse.

## Transitions

`Start(n)` executes once when `pc[n] = "Start"`. An initiator adds its own
identifier to its successor's incoming set; a non-initiator sends nothing.
Either way, it moves to `"Receive"`.

`Handle(n,id)` requires `pc[n] = "Receive"` and `id \in msgs[n]`, and first
removes that identifier from `msgs[n]`.

- A node already in `"lost"` forwards the identifier to its successor.
- A candidate receiving `id < Id[n]` becomes `"lost"` and forwards `id`.
- A candidate receiving `id > Id[n]` discards it.
- A candidate receiving its own identifier discards it and becomes `"won"`.

The receive control location loops.

## Faults

Nodes do not fail. Channels do not lose messages. Membership and identifiers
do not change.

## Fairness

`Spec` is stuttering-closed and weakly fair for each individual node's whole
step relation (`Start(n)` or some enabled `Handle(n,id)`). Do not add strong
fairness.

## Properties

`Safety` includes types and states that any winner is an initiator with the
smallest identifier among all initiators, while every other node is lost.
There is at most one winner.

The liveness claim is conditional. If at least one node starts as a candidate,
eventually some node wins. Do not claim progress without an initiator.

## Observable Interface

Keep every variable, literal, action signature, and required operator exactly
as declared in `interface.yaml`. Helpers and auxiliary variables are allowed
and projected away.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and optional local
helpers. Use direct TLA+.
