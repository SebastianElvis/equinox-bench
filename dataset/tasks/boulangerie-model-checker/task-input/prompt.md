# Natural-language formalization task

## Model

Model a ticket-based mutual-exclusion algorithm for `N`
processes, sequentializing its examination of peers. Safe registers permit
arbitrary intermediate values during a write. `MaxNat` supplies the finite
checker domain and bounds each ticket.

## State

`V3` is each process's ticket and `V1` says it is choosing. `V5` is the
control location. Per-process locals are `V7`, the set of peers still to
examine; `V2`, the largest observed ticket; and `V4`, the peer currently
examined. `V6` additionally remembers the last ticket observed while waiting
on a peer, or -1 before the first observation. Initially tickets and flags
are zero/false, `V7` is empty, `V2` is zero, `V4` is 1, previous values are
-1, and processes are noncritical.

`V5` maps each process to one of nine control labels. `"ncs"` is the
noncritical control. `"e1"` is the arbitrary flag writes before the flag
settles to true. `"e2"` is the ticket scan that computes the maximum. `"e3"`
is the arbitrary ticket writes before the ticket settles. `"e4"` is the
arbitrary flag writes before the flag settles to false. `"w1"` selects a
peer and waits for its choosing flag to clear. `"w2"` waits on that peer's
ticket. `"cs"` is the critical section. `"exit"` is the arbitrary ticket
writes before the ticket settles to zero. The step at `"ncs"` only moves the
process to `"e1"`. The critical step moves the process from `"cs"` to
`"exit"`, and the final exit write returns it to `"ncs"`. When the scan set
is empty, `"e2"` moves to `"e3"`. When the peer set is empty, `"w1"` moves to
`"cs"`. A dismissal at `"w2"` moves to `"cs"` if no peer remains, and to
`"w1"` otherwise. A re-read at `"w2"` stays at `"w2"`.

## Shared-memory interaction

Entry chooses `V2 + 1`. A process with ticket 1 checks only smaller process
ids; otherwise it checks every peer. While waiting, a peer may be dismissed if
its ticket is zero, self has lexicographic priority, or two successive reads
observe a change. This last rule captures the safe-register
argument.

## Transitions

Entry starts with arbitrary Boolean choosing-flag writes before the flag
settles on true and the process scans for the maximum ticket. The next step
allows arbitrary ticket writes before it settles on `V2 + 1`. A second
choosing-flag write phase settles on false. It initializes the peer set based
on whether its ticket is 1. A wait step selects a peer, waits for the peer's
flag to clear, and resets `V6`. The next wait step either dismisses the peer
under one of the three conditions or saves its current ticket and reads it
again. An empty peer set enters the critical section. The critical step
advances to exit. The exit step allows arbitrary ticket writes before it
settles on zero. One per-process action combines all these steps.

## Faults

There are no crashes or weak-memory effects. Arbitrary intermediate safe-
register values are the only nondeterminism beyond scheduling.

## Fairness

For each process, require weak fairness of its combined action whenever it is
outside the noncritical control.

## Properties

Require the standard type invariant and mutual-exclusion property. Also
require the source inductive invariant, deadlock freedom, and starvation
freedom.
`O2` bounds tickets for checking.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxNat`, `N`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
