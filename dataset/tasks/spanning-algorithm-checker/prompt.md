# Natural-language formalization task

## Model

Model processes `Proc` connected by directed relation `nbrs`, with
distinguished `root` and non-process sentinel `NoPrnt`.

## State

`prnt` maps each process to a process or `NoPrnt`; `rpt` maps processes to
Booleans; `msg` is the set of directed construction messages already sent.
Initially all processes are parentless, reports are false, and no message
exists.

## Communication

Messages are persistent ordered pairs, at most one per directed link. The
root may initiate sending; another process may send only after acquiring a
parent.

## Transitions

`CanSend(i,j)` tests adjacency and whether `i` is root or has a parent.
`Send(i)` chooses an eligible unused link. `Update(i,j)` assigns `j` as
`i`'s parent. `Parent(i)` raises `rpt[i]` after parent acquisition. For
selected `i,j`, `Next` prioritizes `Update(i,j)` when non-root parentless `i`
has `j`'s message; otherwise it permits `Send(i)`, `Parent(i)`, or stuttering.

## Faults

There are no failures or loss. `NoPrnt` lies outside `Proc`, `nbrs` contains
only process pairs, and evaluator graphs are root-reachable.

## Fairness

Allow stuttering and require weak fairness of the combined existential
next-step action.

## Properties

`TypeOK` checks parent adjacency, reports, and messages. `Termination`
requires eventual parents for all non-root processes. `OneParent` forbids
parent changes. `SntMsg` prevents parentless non-root senders.

## Observable Interface

Expose exactly:

- Constants: `Proc`, `NoPrnt`, `root`, `nbrs`
- Variables: `prnt`, `rpt`, `msg`
- Actions: `Update(i, j)`, `Send(i)`, `Parent(i)`
- Operators: `CanSend(i, j)`, `Init`, `Next`, `Spec`, `TypeOK`,
  `Termination`, `OneParent`, `SntMsg`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, preserving the
required interface and behavior.

## Source record
The behavior comes from the pinned
[tree module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/spanning/spanning.tla)
and [finite checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/spanning/MC_spanning.tla).
