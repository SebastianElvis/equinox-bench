# Natural-language formalization task

## Model

Model processes `Proc` connected by directed relation `nbrs`, with
distinguished `root` and non-process sentinel `NoPrnt`.

## State

`V2` maps each process to a process or `NoPrnt`; `V3` maps processes to
Booleans; `V1` is the set of directed construction messages already sent.
Initially all processes are parentless, reports are false, and no message
exists.

## Communication

Messages are persistent ordered pairs, at most one per directed link. The
root may initiate sending; another process may send only after acquiring a
parent.

## Transitions

A send-permission helper takes two processes. It tests their adjacency and
whether the first process is the root or has a parent. A send action takes one
process and chooses an eligible unused link. A parent-update action takes two
processes and assigns the second process as the first process's parent. A
parent-report action takes one process and raises `V3` for it after parent
acquisition. For two selected processes, `Next` prioritizes the parent-update
action when a non-root parentless process has the other process's message.
Otherwise, it permits the send action, the parent-report action, or stuttering.

## Faults

There are no failures or loss. `NoPrnt` lies outside `Proc`, `nbrs` contains
only process pairs, and evaluator graphs are root-reachable.

## Fairness

Allow stuttering and require weak fairness of the combined existential
next-step action.

## Properties

The type invariant checks parent adjacency, reports, and messages. The
termination property requires eventual parents for all non-root processes.
The stable-parent property forbids parent changes. The sender property
prevents parentless non-root senders.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NoPrnt`, `Proc`, `nbrs`, `root`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+, preserving the
required interface and behavior.
