# Natural-language formalization task

## Model

Model the Herlihy-Wing bounded concurrent queue augmented with a prophecy
sequence. `Values` is the item set, `Producers` and `Consumers` are finite
thread sets, and `Nmax` bounds array slots. `null` is outside `Values`.

## State

The queue record `q` has a one-based `back` counter and an array `items`
initially filled with null. Public per-thread maps `op`, `arg`, `rval`, and
`done` expose invocation and response state. `p` is the prophecy sequence.
`pc`, `stack`, and procedure locals `x`, `i`, `j`, `y`, and `range` record the
interleaved PlusCal control state.

Initially public operations are empty and done, the back counter is 1, every
slot is null, the prophecy is empty, and producers and consumers begin at their
invocation controls.

## Shared-memory interaction

Enqueue reserves an array index by atomically reading and incrementing `back`,
then stores its value in a separate step. Dequeue repeatedly snapshots the
allocated range and scans from slot 1, atomically swapping a slot to null.
Thus a later enqueue may fill before an earlier reservation.

## Transitions

- A producer invocation first appends an arbitrary value to prophecy, then
  independently chooses its enqueue argument and marks the operation active.
- Enqueue step `E1` reserves the old `back` index and increments `back`; `E2`
  stores the argument; `E3` returns. Completion sets `done` and terminates that
  producer.
- A consumer invocation marks dequeue active. `D1` through `D4` repeatedly
  snapshot `back - 1` and scan indices from 1 through that range.
- `D5` may access only a null slot or a slot containing the head of prophecy;
  it atomically reads that slot and replaces it with null. A null result
  continues scanning. A value result is placed in `rval`, the prophecy head is
  removed, and the procedure returns. Completion sets `done` and terminates.
- `Terminating` permits stuttering only after every thread is at `"Done"`.

## Faults

There are no faults, memory reclamation, or weak-memory effects. The finite
array is the only capacity bound.

## Fairness

No fairness condition is imposed by `Spec`.

## Properties

`Termination` says every thread eventually reaches `"Done"`. The prophecy
guard constrains successful dequeues to the foretold value order.

## Observable Interface

Expose exactly:

- Constants: `Values`, `Producers`, `Consumers`, `Nmax`, `defaultInitValue`
- Variables: `pc`, `op`, `arg`, `rval`, `done`, `q`, `p`, `stack`, `x`, `i`,
  `j`, `y`, `range`
- Actions: `E1(self)`, `E2(self)`, `E3(self)`, `Enq(self)`, `D1(self)` through
  `D9(self)`, `Deq(self)`, `enq(self)`, `enqdone(self)`, `deq(self)`,
  `deqdone(self)`, `Terminating`
- Operators: `null`, `ProcSet`, `Init`, `Next`, `Spec`, `Termination`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned
[Herlihy-Wing prophecy queue model](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/HWQueueProphecy.tla)
and its [artifact README](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/README.md).
