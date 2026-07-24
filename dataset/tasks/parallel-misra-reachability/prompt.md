# Natural-language formalization task

## Model

Model directed graph `Nodes` with successor function `Succ`, root `Root`, and
concurrent workers `Procs`. Workers collectively compute exactly the nodes
reachable from the root.

## State

`marked` is the shared set already classified reachable. `vroot` is a shared
frontier. Per worker, `pc` is its control location, `u` is a selected frontier
node, and `toVroot` is a privately accumulated successor set awaiting merge.

## Communication

Workers coordinate through atomic shared-set updates; there are no messages.
Selecting work, traversing successors, and merging private discoveries are
separate steps.

## Transitions

At `a(self)`, a worker selects/removes a frontier node or finishes if none
exists. At `b(self)`, it adds the selected node to `marked` and computes
unmarked successors into private `toVroot`. At `c(self)`, it atomically merges
that set into `vroot` and begins another iteration. `Next` schedules one
worker. `Terminating` stutters after every worker is done.

## Faults

No worker failures or weak-memory effects are modeled.

## Fairness

`Spec` permits stuttering and imposes no fairness; `Termination` is a
diagnostic temporal formula.

## Properties

`Inv` preserves reachability and partitioning of shared/private work.
`Refines` maps the union of shared and private frontier state to the
sequential reachability specification. At termination, `marked` must equal
`Reachable`.

## Observable Interface

Expose constants `Nodes`, `Succ`, `Root`, `Procs`; variables `marked`,
`vroot`, `pc`, `u`, `toVroot`; `Reachable`, `Init`, `a(self)`, `b(self)`,
`c(self)`, `p(self)`, `Terminating`, `Next`, `Spec`, `Termination`, `Inv`,
`vrootBar`, `pcBar`, `Refines`. Retain the concrete Apalache instance values
and annotations.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned [parallel algorithm](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/ParReach.tla),
[sequential abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/Reachable.tla),
and [Apalache instance](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MisraReachability/APParReach.tla).
