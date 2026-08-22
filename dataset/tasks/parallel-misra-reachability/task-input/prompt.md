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

At `A2(self)`, a worker selects/removes a frontier node or finishes if none
exists. At `A3(self)`, it adds the selected node to `V1` and computes
unmarked successors into private `V3`. At `A4(self)`, it atomically merges
that set into `V5` and begins another iteration. `Next` schedules one
worker. `A1` stutters after every worker is done.

## Faults

No worker failures or weak-memory effects are modeled.

## Fairness

`Spec` permits stuttering and imposes no fairness; `O12` is a
diagnostic temporal formula.

## Properties

`O2` preserves reachability and partitioning of shared/private work.
`O9` maps the union of shared and private frontier state to the
sequential reachability specification. At termination, `V1` must equal
`O7`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Nodes`, `Procs`, `Root`, `Succ`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1`, `A2(self)`, `A3(self)`, `A4(self)`, `A5(self)`
- Operators: `Init`, `Next`, `O1(m, n)`, `O10`, `O11`, `O12`, `O13`, `O14`, `O2`, `O3(p, m, n)`, `O4`, `O5`, `O6`, `O7`, `O8(S)`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
