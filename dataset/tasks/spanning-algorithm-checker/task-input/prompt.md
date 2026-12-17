# Natural-language formalization task

## Model

Model processes `Proc` connected by directed relation `nbrs`, with
distinguished `root` and non-process sentinel `NoPrnt`.

`O1` is the finite relation `{<<1, 2>>, <<1, 3>>}`. The finite configuration
replaces `nbrs` with this relation.

## State

`V2` maps each process to a process or `NoPrnt`; `V3` maps processes to
Booleans; `V1` is the set of directed construction messages already sent.
Initially all processes are parentless, reports are false, and no message
exists.

## Communication

Messages are persistent ordered pairs, at most one per directed link. The
message from process `i` to process `k` is the pair `<<i, k>>`, with the
sender first. The
root may initiate sending; another process may send only after acquiring a
parent.

## Transitions

A send-permission helper takes two processes `i` and `k`. It tests that
`<<i, k>>` is in `nbrs` and that `i` is the root or has a parent. A send
action takes one process `i`. It chooses a process `k` such that the helper
permits the send and `<<i, k>>` is not in `V1`, and it adds `<<i, k>>` to
`V1`. A parent-update action takes two processes and assigns the second
process as the first process's parent. A parent-report action takes one
process that has a parent and whose `V3` entry is false, and it sets that
entry to true. Each action changes only the variable that it names.

`Next` selects two processes `i` and `j`. If `i` is not the root, `i` has no
parent, and `<<j, i>>` is in `V1`, then `Next` performs only the
parent-update action for `i` and `j`. Otherwise, it permits the send action
for `i`, the parent-report action for `i`, or stuttering.

## Faults

There are no failures or loss. `NoPrnt` lies outside `Proc`, `nbrs` contains
only process pairs, and evaluator graphs are root-reachable.

## Fairness

Allow stuttering and require weak fairness of the combined existential
next-step action.

## Properties

The type invariant checks parent adjacency, reports, and messages. At the
finite configuration, its parent-adjacency part fails. Do not check it as an
invariant. The
termination property requires eventual parents for all non-root processes.
The stable-parent property forbids parent changes. The sender property
prevents parentless non-root senders.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NoPrnt`, `Proc`, `nbrs`, `root`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1`

## Deliverables

Write executable `Solution.tla` in direct TLA+, preserving the
required interface and behavior.
