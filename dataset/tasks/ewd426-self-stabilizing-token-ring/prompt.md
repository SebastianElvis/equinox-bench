# Natural-language formalization task

## Model

Model `N` nodes numbered zero through `N-1` in a directed ring. Every node
holds one value from zero through `M-1`. Require positive `N` and `M`, with
`N <= M + 1`.

## State

The sole variable `c` maps every node to its modular value. The algorithm is
self-stabilizing, so every well-typed assignment is an initial state.

## Communication

There are no explicit messages. A step atomically reads a predecessor's
current value and changes one node.

## Transitions

`CreateToken` is enabled at node zero when its value equals the last node's
value; it replaces node zero's value by the last value plus one modulo `M`.
For nonzero `i`, `PassToken(i)` is enabled when `c[i]` differs from
`c[i-1]`; it copies the predecessor value to `i`. `Next` is their
nondeterministic disjunction.

## Faults

The arbitrary initial state represents transient corruption before execution.
There are no subsequent faults, crashes, or non-atomic accesses.

## Fairness

Allow stuttering and require weak fairness of `Next`.

## Properties

`TypeOK` checks the node-to-value function. `UniqueToken` holds when the ring
can be split at some position so all earlier positions equal node zero and
all later positions equal node zero minus one modulo `M`; the split after the
last node represents the token at node zero. `Stab` requires eventual
permanent `UniqueToken`.

## Observable Interface

Expose exactly:

- Constants: `N`, `M`
- Variable: `c`
- Actions: `CreateToken`, `PassToken(i)`
- Operators: `Node`, `TypeOK`, `Init`, `Next`, `Spec`, `UniqueToken`, `Stab`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal and preserve the
observable action granularity.

## Source record
This prompt paraphrases the pinned
[self-stabilizing ring specification](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/TokenRing.tla),
which models the algorithm introduced in EWD426.
