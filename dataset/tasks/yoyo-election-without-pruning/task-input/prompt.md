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

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1(n)`, `A2(n)`, `A3(n)`, `A4(n)`, `A5(n)`, `A6(n)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12(s, v)`, `O13(n)`, `O14(s, r)`, `O2`, `O3`, `O4(S)`, `O5`, `O6`, `O7(n)`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla`.
