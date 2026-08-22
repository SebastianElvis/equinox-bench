# Natural-language formalization task

## Model

Model connected loop-free undirected integer nodes, initially orienting every
edge from smaller to larger identity. Nodes may become inactive through
pruning; an isolated active node is leader.

## State

Expose `V1`, `V5`, `V2`, `V4`, and set `V3`. Down
messages carry values; up messages carry yes/no plus a prune flag.

## Communication

At most one phase message per neighbor is pending. Down evidence is retained
until up processing.

## Transitions

Down propagation forwards minimum candidate identities. During up processing,
choose one incoming sender to keep for each distinct value and prune duplicate
paths. A one-input sink prunes itself inactive. Negative replies reverse
unpruned edges. Sources incorporate replies and start the next round. The
minimum identity eventually remains as isolated leader.

## Faults

No faults.

## Fairness

Weak fairness applies to `Next`.

## Properties

Require `O12`, `O7`, `O11`, `O3`, and
`O2`; retain diagnostic `O6` and
`O9`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1(n)`, `A2(n)`, `A3(n)`, `A4(n)`, `A5(n)`, `A6(n)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13(s, v)`, `O14(n)`, `O15(s, r, p)`, `O2`, `O3`, `O4`, `O5(S)`, `O6`, `O7`, `O8(n)`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla`, preserving nondeterministic per-value
path selection.
