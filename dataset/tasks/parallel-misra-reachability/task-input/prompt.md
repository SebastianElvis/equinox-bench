# Natural-language formalization task

## Model

Model directed graph `Nodes` with successor function `Succ`, root `Root`, and
concurrent workers `Procs`. Workers collectively compute exactly the nodes
reachable from the root.

## State

`V1` is the shared set already classified reachable. `V5` is a shared
frontier. Per worker, `V2` is its control location, `V4` is a selected frontier
node, and `V3` is a privately accumulated successor set awaiting merge.

## Communication

Workers coordinate through atomic shared-set updates; there are no messages.
Selecting work, traversing successors, and merging private discoveries are
separate steps.

## Transitions

At `A2(self)`, a worker selects a frontier node without removing it, or
finishes if the frontier is empty. At `A3(self)`, an unmarked selected node is
added to `V1`, its complete successor set is stored in private `V3`, and the
worker enters the merge loop. If the node is already marked, the worker
removes it from `V5` and starts another iteration. At `A4(self)`, the worker
moves one node from its private set into `V5`. It returns to selection only
when the private set is empty. `A5(self)` is the disjunction of `A2(self)`,
`A3(self)`, and `A4(self)`. `Next` schedules one worker. `A1` stutters after
every worker is done.

## Faults

No worker failures or weak-memory effects are modeled.

## Fairness

`Spec` permits stuttering and applies weak fairness to `A5(self)` for every
worker. `O12` requires every worker eventually to reach `"Done"`.

## Properties

`O2` gives the stated set and function types. It also requires `V3[q]` to be
empty outside `"c"` and requires `V4[q]` to be in `V5 \union V1` at `"b"`.
`O14` is `V5` union all private `V3` sets. `O13` is `"Done"` only when every
worker is done and is `"a"` otherwise. `O9` applies these two mappings to the
sequential reachability behavior. At termination, `V1` equals `O7`. The
pinned config checks only `O2`.

`O3(p, m, n)` tests whether sequence `p` is a nonempty path from `m` to `n`.
`O1(m, n)` states that such a path exists. `O8(S)` returns all nodes reachable
from set `S`, and `O7` is `O8({Root})`. `O5` is `Procs`. The finite wrapper
sets `O4` to `{"n1_OF_NODE", "n2_OF_NODE", "n3_OF_NODE"}`, `O6` to
`{"p1_OF_PROC", "p2_OF_PROC"}`, `O10` to `"n1_OF_NODE"`, and `O11[n]` to
every value in `O4` other than `n`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Nodes`, `Procs`, `Root`, `Succ`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1`, `A2(self)`, `A3(self)`, `A4(self)`, `A5(self)`
- Operators: `Init`, `Next`, `O1(m, n)`, `O10`, `O11`, `O12`, `O13`, `O14`, `O2`, `O3(p, m, n)`, `O4`, `O5`, `O6`, `O7`, `O8(S)`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
