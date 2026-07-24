# Natural-language formalization task

## Model

Model connected loop-free undirected integer nodes, initially orienting every
edge from smaller to larger identity. Nodes may become inactive through
pruning; an isolated active node is leader.

## State

Expose `active`, `phase`, `incoming`, `outgoing`, and set `mailbox`. Down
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

Require `TypeOK`, `NeighborInv`, `Termination`, `Liveness`, and
`FinishIffTerminated`; retain diagnostic `MoreThanOneSource` and
`NoNewSource`.

## Observable Interface

Expose exactly:

- Constants: `Nodes`, `Edges`
- Variables: `active`, `phase`, `incoming`, `outgoing`, `mailbox`
- Actions: `DownSource(n)`, `DownOther(n)`, `Down(n)`, `UpSource(n)`,
  `UpOther(n)`, `Up(n)`
- Message and classification helpers: `Neighbors(n)`, `Min(S)`, `kind(n)`,
  `Messages`, `downMsg(s, v)`, `upMsg(s, r, p)`
- Operators: `TypeOK`, `Init`, `Next`, `Spec`, `MoreThanOneSource`,
  `NeighborInv`, `NoNewSource`, `Termination`, `Liveness`,
  `FinishIffTerminated`

## Deliverables

Write executable `Solution.tla`, preserving nondeterministic per-value
path selection.

## Source record
Grounded in the pinned [pruning election model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/YoYo/YoYoPruning.tla).
