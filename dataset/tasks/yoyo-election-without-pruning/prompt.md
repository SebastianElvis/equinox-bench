# Natural-language formalization task

## Model

Model a connected loop-free undirected graph with unique integer `Nodes` and
`Edges`. Initially orient edges from smaller to larger identity. Sources have
no incoming edges, sinks no outgoing edges.

## State

Per node expose `phase` (down/up), `incoming`, `outgoing`, and set `mailbox`.
Down messages carry sender/value; up messages carry sender and yes/no reply.

## Communication

Each phase has at most one pending message per neighbor. Down messages remain
through the corresponding up phase.

## Transitions

Sources send identity down; other nodes wait for every incoming value and
forward the minimum. Sinks start replies. A node sends yes toward neighbors
that supplied the minimum only if all outgoing replies are yes; otherwise it
sends no. Every no reverses its edge. Sources consume all replies and begin
the next round. No edge/node is pruned.

## Faults

No faults.

## Fairness

Weak fairness applies to `Next`.

## Properties

Require `TypeOK`, `NeighborInv`, `NoNewSource`, eventual permanent
`Stabilization` with only the minimum source, and `Liveness`.

## Observable Interface

Expose exactly:

- Constants: `Nodes`, `Edges`
- Variables: `phase`, `incoming`, `outgoing`, `mailbox`
- Actions: `DownSource(n)`, `DownOther(n)`, `Down(n)`, `UpSource(n)`,
  `UpOther(n)`, `Up(n)`
- Message and classification helpers: `Neighbors(n)`, `Min(S)`, `kind(n)`,
  `Messages`, `downMsg(s, v)`, `upMsg(s, r)`
- Operators: `TypeOK`, `Init`, `Next`, `Spec`, `MoreThanOneSource`,
  `NeighborInv`, `NoNewSource`, `Stabilization`, `Liveness`

## Deliverables

Write executable `Solution.tla`.

## Source record
Grounded in the pinned [unpruned election model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/YoYo/YoYoNoPruning.tla).
