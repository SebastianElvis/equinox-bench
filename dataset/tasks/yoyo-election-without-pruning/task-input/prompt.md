# Natural-language formalization task

## Model

Model a connected loop-free undirected graph with unique integer `O9` and
`O1`. Initially orient edges from smaller to larger identity. Sources have
no incoming edges, sinks no outgoing edges.

## State

Per node expose `V4` (down/up), `V1`, `V3`, and set `V2`.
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

Require `O11`, `O6`, `O8`, eventual permanent
`O10` with only the minimum source, and `O2`.

## Observable Interface

Expose exactly:

- Constants: `O9`, `O1`
- Variables: `V4`, `V1`, `V3`, `V2`
- Actions: `A3(n)`, `A2(n)`, `A1(n)`, `A6(n)`,
  `A5(n)`, `A4(n)`
- Message and classification helpers: `O7(n)`, `O4(S)`, `O13(n)`,
  `O3`, `O12(s, v)`, `O14(s, r)`
- Operators: `O11`, `Init`, `Next`, `Spec`, `O5`,
  `O6`, `O8`, `O10`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
