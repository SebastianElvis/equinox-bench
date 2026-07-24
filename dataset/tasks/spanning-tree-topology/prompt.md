# Natural-language formalization task

## Model

Model a connected undirected graph. `Nodes` is a finite nonempty set,
`Edges` is a set of two-element subsets of `Nodes`, and `Root` is a member of
`Nodes`. `MaxCardinality` is a natural number at least as large as the number
of nodes. Each node asynchronously improves its parent/distance estimate
toward the root.

## State

`mom[n]` is the selected parent (initially the node itself) and `dist[n]` is a
natural distance estimate (initially zero at the root and the maximum bound
elsewhere).

## Communication

There are no explicit messages. A step atomically reads neighbor distance and
updates one node.

## Transitions

`Next` chooses a node `n` and a neighbor `m` whose distance is strictly less
than `dist[n] + 1`. It then nondeterministically chooses an integer `d` in the
inclusive range from `dist[m] + 1` through `dist[n] - 1`, sets `mom[n]` to
`m`, and sets `dist[n]` to `d`. The enabling range is empty for the root, so
the root never changes.

## Faults

No faults; the graph is connected, undirected, and loop-free.

## Fairness

Require weak fairness of combined `Next`.

## Properties

`TypeOK` types parents/distances. `PostCondition` requires parent links to
form a rooted spanning tree with distances matching path length. `Safety`
says every terminal state satisfies it; `Liveness` requires eventual
disabledness of `Next`.

## Observable Interface

Expose exactly:

- Constants: `Nodes`, `Edges`, `Root`, `MaxCardinality`
- Variables: `mom`, `dist`
- Operators: `Nbrs(n)`, `TypeOK`, `Init`, `Next`, `Spec`, `PostCondition`,
  `Safety`, `Liveness`

## Deliverables

Write executable `Solution.tla`.

## Source record
Grounded in the pinned [topology-sensitive spanning-tree model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTree.tla).
