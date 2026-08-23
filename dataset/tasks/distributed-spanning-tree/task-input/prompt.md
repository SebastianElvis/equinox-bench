# Natural-language formalization task

## Model

Model a finite set `Proc` of processes connected by the directed adjacency
relation `nbrs`. A distinguished process `root` starts a distributed tree
construction. `NoPrnt` is a sentinel outside `Proc`.

## State

`V2` maps each process to either a process or `NoPrnt`. `V3` records, for
each process, whether it has reported that it has a parent. `V1` is a set of
directed process pairs representing sent construction messages. Initially
every parent is `NoPrnt`, every report flag is false, and `V1` is empty.

## Communication

Messages are persistent facts rather than consumable queue entries. A process
may send at most one message over each directed adjacency. The root may send
immediately; another process may send only after acquiring a parent.

## Transitions

`O1(i,j)` holds exactly when `i` can currently send to adjacent `j`.
`O10(i,j)` lets non-root parentless `i`, after receiving a message from
`j`, choose `j` as its parent. `O6(i)` chooses an eligible unused outgoing
link and records its message. `O4(i)` changes only `V3[i]` from false to
true after `i` has a parent.

`Next` selects `i,j`. If non-root parentless `i` has a message from `j`, it
must take `O10(i,j)`; otherwise it may take `O6(i)`, `O4(i)`, or a
stuttering step.

## Faults

There are no process or communication faults. Assume `NoPrnt` is not a
process and `nbrs` contains only process pairs. Evaluator topologies are
reachable from the root.

## Fairness

`Spec` combines `Init`, the stuttering closure of `Next`, and weak fairness of
the combined existential next-step action.

## Properties

`O9` types parents, reports, and messages. `O8` says eventually
every non-root process has an adjacent parent. `O3` says a chosen
parent never changes. `O7` says a parentless non-root process has not sent
any message.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NoPrnt`, `Proc`, `nbrs`, `root`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1(i, j)`, `O10(i, j)`, `O11`, `O12`, `O2`, `O3`, `O4(i)`, `O5`, `O6(i)`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Helpers are allowed
without changing the required interface or behavior.
