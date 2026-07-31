# Natural-language formalization task

## Model

Model a root-directed spanning-forest construction over every undirected
topology on finite `Nodes`. `Root` is a node and `MaxCardinality` is a natural
upper bound at least as large as the node set.

## State

`V1` is chosen initially as any set of two-element subsets of `Nodes`, so
one model explores every simple undirected graph on those nodes. `V2[n]` is
node `n`'s current distance estimate and `V3[n]` its parent. Initially every
node is its own parent; the root has distance zero and every other node has
distance `MaxCardinality`.

## Communication

There are no explicit messages. `O2(n)` derives the neighbors of `n` from
the immutable topology selected in the initial state.

## Transitions

`Next` chooses a node `n` and neighbor `m` whose estimate can improve `n`.
It then nondeterministically chooses a new estimate from the integers between
`V2[m] + 1` and `V2[n] - 1`, assigns `m` as `n`'s parent, and leaves
`V1` unchanged.

## Faults

There are no process failures, topology changes after initialization, message
faults, or weak-memory effects. Disconnected initial graphs are allowed.

## Fairness

`Spec` permits stuttering and requires weak fairness of the aggregate `Next`
action.

## Properties

`O5` types parents, distances, and simple undirected edges.
`O3` classifies each node as the root, an unreachable fixed point,
or a reachable node whose parent is a neighbor exactly one level closer.
`O4` requires that every terminal state satisfies this condition.
`O1` requires eventually reaching it.

## Observable Interface

- Constants: `Nodes, Root, MaxCardinality`
- Variables: `V3, V2, V1`
- Required operators: `Nbrs(n), TypeOK, Init, Next, Spec, PostCondition,
  Safety, Liveness`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
