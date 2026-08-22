# Natural-language formalization task

## Model

Model an undirected graph. `Nodes` is a finite nonempty set,
`Edges` is a set of two-element subsets of `Nodes`, and `Root` is a member of
`Nodes`. `MaxCardinality` is a natural number at least as large as the number
of nodes. Each node asynchronously improves its parent/distance estimate
toward the root.

## State

`V2[n]` is the selected parent (initially the node itself) and `V1[n]` is a
natural distance estimate (initially zero at the root and the maximum bound
elsewhere).

## Communication

There are no explicit messages. A step atomically reads neighbor distance and
updates one node.

## Transitions

`Next` chooses a node `n` and a neighbor `m` whose distance is strictly less
than `V1[n] + 1`. It then nondeterministically chooses an integer `d` in the
inclusive range from `V1[m] + 1` through `V1[n] - 1`, sets `V2[n]` to
`m`, and sets `V1[n]` to `d`. The enabling range is empty for the root, so
the root never changes.

## Faults

No faults. The graph is undirected and loop-free. It can be disconnected.

## Fairness

Require weak fairness of combined `Next`.

## Properties

`O5` types parents and distances. `O3` requires the root to select itself at
distance zero. Each reachable non-root node selects a neighbor at the prior
distance. Each unreachable node selects itself at `MaxCardinality` and has
only neighbors at that distance. `O4` says every terminal state satisfies
`O3`. `O1` requires eventual disabledness of `Next`.

## Observable Interface

Expose exactly:

- Constants: `Nodes`, `Edges`, `Root`, `MaxCardinality`
- Variables: `V2`, `V1`
- Operators: `O2(n)`, `O5`, `Init`, `Next`, `Spec`, `O3`,
  `O4`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
