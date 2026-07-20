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

Expose constants `Nodes`, `Edges`; variables `phase`, `incoming`, `outgoing`,
`mailbox`; message/kind helpers; every `Down*` and `Up*` action; `Init`,
`Next`, `Spec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla`.

## Provenance

Grounded in the pinned [unpruned election model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/YoYo/YoYoNoPruning.tla).
