# Natural-language formalization task

## Model

Model a diffusing computation on finite processes `Procs`, directed
non-self-loop communication edges `Edges`, and a distinguished `Leader` with
no incoming edges. Initially only the leader is active.

## State

`active[p]` records whether process `p` is computing. Per edge,
`sentUnacked` counts work messages whose acknowledgment is expected,
`rcvdUnacked` counts received work not yet acknowledged, `msgs` counts work
in transit, and `acks` counts acknowledgments in transit. For each non-leader,
`upEdge` is the edge from its current overlay-tree parent or `NotAnEdge`.
Initially all counters are zero and the overlay is empty.

## Communication

Reliable natural-number counters abstract asynchronous unordered application
messages and reverse-direction acknowledgments. Application work follows a
directed edge; its acknowledgment returns to that edge's sender.

## Transitions

- `SendMsg(p)` lets an active process choose an outgoing edge, add one work
  message, and increment its expected-acknowledgment count.
- `RcvMsg(p)` consumes work on an incoming edge, adds acknowledgment debt, and
  activates `p`. If `p` was neutral before receipt, that arrival edge becomes
  its overlay parent.
- `SendAck(p)` consumes acknowledgment debt on an incoming edge and emits an
  acknowledgment. Debt on a non-parent edge may be discharged immediately.
  The final debt to the parent may be discharged only if the process is
  inactive and has no other debt or expected acknowledgment; this makes the
  process neutral and removes its parent edge.
- `RcvAck(p)` consumes an acknowledgment on an outgoing edge and decrements
  the corresponding expected count. `Idle(p)` makes `p` inactive. `Next`
  nondeterministically chooses one process and one enabled action.

## Faults

Processes do not crash and messages are not lost, duplicated, or fabricated.
Delivery is asynchronous and unordered.

## Fairness

`Spec` permits stuttering and requires weak fairness of the aggregate `Next`
action.

## Properties

`neutral(p)` means inactive with neither incoming acknowledgment debt nor
unacknowledged outgoing work. `CountersConsistent` balances all four counters
on every edge. `TreeWithRoot` says that nonempty parent edges form a tree
rooted at `Leader` whose nodes are non-neutral. `DT1Inv` prevents the leader
from detecting termination prematurely. `Terminated` means all processes are
inactive and no work is in transit. `DT2` requires eventual leader neutrality
after termination.

## Observable Interface

- Constants: `Procs, Leader, Edges`
- Variables: `active, sentUnacked, rcvdUnacked, upEdge, msgs, acks`
- Required actions: `SendMsg(p), RcvAck(p), SendAck(p), RcvMsg(p), Idle(p)`
- Required operators: `InEdges(p), OutEdges(p), NotAnEdge, TypeOK,
  neutral(p), Init, Next, Spec, CountersConsistent, TreeWithRoot, DT1Inv,
  Terminated, DT2, StableUpEdge`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[Dijkstra–Scholten algorithm module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/EWD687a.tla),
[finite model-checking instance](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/MCEWD687a.tla),
[artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/README.md),
and [EWD 687a manuscript](https://www.cs.utexas.edu/~EWD/transcriptions/EWD06xx/EWD687a.html).
