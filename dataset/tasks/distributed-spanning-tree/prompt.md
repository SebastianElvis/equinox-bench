# Natural-language formalization task

## Model

Model a finite set `Proc` of processes connected by the directed adjacency
relation `nbrs`. A distinguished process `root` starts a distributed tree
construction. `NoPrnt` is a sentinel outside `Proc`.

## State

`prnt` maps each process to either a process or `NoPrnt`. `rpt` records, for
each process, whether it has reported that it has a parent. `msg` is a set of
directed process pairs representing sent construction messages. Initially
every parent is `NoPrnt`, every report flag is false, and `msg` is empty.

## Communication

Messages are persistent facts rather than consumable queue entries. A process
may send at most one message over each directed adjacency. The root may send
immediately; another process may send only after acquiring a parent.

## Transitions

`CanSend(i,j)` holds exactly when `i` can currently send to adjacent `j`.
`Update(i,j)` lets non-root parentless `i`, after receiving a message from
`j`, choose `j` as its parent. `Send(i)` chooses an eligible unused outgoing
link and records its message. `Parent(i)` changes only `rpt[i]` from false to
true after `i` has a parent.

`Next` selects `i,j`. If non-root parentless `i` has a message from `j`, it
must take `Update(i,j)`; otherwise it may take `Send(i)`, `Parent(i)`, or a
stuttering step.

## Faults

There are no process or communication faults. Assume `NoPrnt` is not a
process and `nbrs` contains only process pairs. Evaluator topologies are
reachable from the root.

## Fairness

`Spec` combines `Init`, the stuttering closure of `Next`, and weak fairness of
the combined existential next-step action.

## Properties

`TypeOK` types parents, reports, and messages. `Termination` says eventually
every non-root process has an adjacent parent. `OneParent` says a chosen
parent never changes. `SntMsg` says a parentless non-root process has not sent
any message.

## Observable Interface

Expose exactly:

- Constants: `Proc`, `NoPrnt`, `root`, `nbrs`
- Variables: `prnt`, `rpt`, `msg`
- Actions: `Update(i, j)`, `Send(i)`, `Parent(i)`
- Operators: `CanSend(i, j)`, `Init`, `Next`, `Spec`, `TypeOK`,
  `Termination`, `OneParent`, `SntMsg`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Helpers are allowed
without changing the required interface or behavior.

## Source record
This task paraphrases the pinned
[tree-construction specification](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/spanning/spanning.tla)
and uses its
[Apalache instance](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/spanning/APspanning.tla).
