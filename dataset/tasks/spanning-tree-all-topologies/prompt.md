# Natural-language formalization task

## Model

Model a root-directed spanning-forest construction over every undirected
topology on finite `Nodes`. `Root` is a node and `MaxCardinality` is a natural
upper bound at least as large as the node set.

## State

`Edges` is chosen initially as any set of two-element subsets of `Nodes`, so
one model explores every simple undirected graph on those nodes. `dist[n]` is
node `n`'s current distance estimate and `mom[n]` its parent. Initially every
node is its own parent; the root has distance zero and every other node has
distance `MaxCardinality`.

## Communication

There are no explicit messages. `Nbrs(n)` derives the neighbors of `n` from
the immutable topology selected in the initial state.

## Transitions

`Next` chooses a node `n` and neighbor `m` whose estimate can improve `n`.
It then nondeterministically chooses a new estimate from the integers between
`dist[m] + 1` and `dist[n] - 1`, assigns `m` as `n`'s parent, and leaves
`Edges` unchanged.

## Faults

There are no process failures, topology changes after initialization, message
faults, or weak-memory effects. Disconnected initial graphs are allowed.

## Fairness

`Spec` permits stuttering and requires weak fairness of the aggregate `Next`
action.

## Properties

`TypeOK` types parents, distances, and simple undirected edges.
`PostCondition` classifies each node as the root, an unreachable fixed point,
or a reachable node whose parent is a neighbor exactly one level closer.
`Safety` requires that every terminal state satisfies this condition.
`Liveness` requires eventually reaching it.

## Observable Interface

- Constants: `Nodes, Root, MaxCardinality`
- Variables: `mom, dist, Edges`
- Required operators: `Nbrs(n), TypeOK, Init, Next, Spec, PostCondition,
  Safety, Liveness`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[all-topologies spanning-tree module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest.tla),
[four-node exhaustive configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTreeTest4Nodes.cfg),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/README.txt).
