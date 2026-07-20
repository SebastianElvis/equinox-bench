# Natural-language formalization task

## Model

Model connected undirected graph `Nodes`,`Edges` with distinguished `Root`
and finite distance bound `MaxCardinality`. Each node asynchronously improves
its parent/distance estimate toward the root.

## State

`mom[n]` is the selected parent (initially the node itself) and `dist[n]` is a
natural distance estimate (initially zero at the root and the maximum bound
elsewhere).

## Communication

There are no explicit messages. A step atomically reads neighbor distance and
updates one node.

## Transitions

`Next` chooses a non-root node and a neighbor whose finite distance plus one
is strictly smaller than the node's current distance; it sets that neighbor
as parent and installs the improved distance. The root never changes.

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

Expose constants `Nodes`, `Edges`, `Root`, `MaxCardinality`; variables `mom`,
`dist`; `Nbrs(n)`, `TypeOK`, `Init`, `Next`, `Spec`, `PostCondition`,
`Safety`, `Liveness`.

## Deliverables

Write executable `Solution.tla`.

## Provenance

Grounded in the pinned [topology-sensitive spanning-tree model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpanningTree/SpanTree.tla).
