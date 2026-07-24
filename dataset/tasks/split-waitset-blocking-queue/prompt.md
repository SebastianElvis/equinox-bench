# Natural-language formalization task

## Model

Model a bounded first-in-first-out blocking queue with nonempty disjoint sets
`Producers` and `Consumers` and positive capacity `BufCapacity`. The
implementation maintains separate producer and consumer wait sets and refines
an abstract queue with one combined wait set.

## State

`buffer` is a sequence of producer identifiers used as data items.
`waitSetP` contains blocked producers and `waitSetC` contains blocked
consumers. Initially the buffer and both wait sets are empty.
`RunningThreads` contains all producer and consumer identifiers absent from
the union of the wait sets.

## Shared-memory interaction

When passed a wait set, notification either leaves an empty set unchanged or
nondeterministically removes one member. Waiting adds the acting thread to its
own side's wait set without changing the buffer.

A producer not already in `waitSetP` appends its data when the buffer has
space and may wake one consumer; when full, it joins `waitSetP`. A consumer
not already in `waitSetC` removes the buffer head when nonempty and may wake
one producer; when empty, it joins `waitSetC`.

## Transitions

The next-state relation nondeterministically selects any producer to put its
own identifier as data or any consumer to get one item. Each put or get
atomically performs its buffer operation or blocking step together with the
corresponding wait-set update. The specification permits stuttering.

## Faults

There are no crashes, cancellation, data corruption, dynamic threads,
spurious removal from a wait set, or weak-memory effects. Notification may
choose any one eligible opposite-side waiter and may leave all waiters blocked
when the opposite wait set is empty.

## Fairness

No fairness condition is imposed.

## Properties

Type correctness requires a buffer of producer identifiers no longer than
`BufCapacity`, a producer-only `waitSetP`, and a consumer-only `waitSetC`.
For refinement, the abstract queue observes the same `buffer` and maps its
single wait set to the union of the two concrete wait sets. The exposed
behavior must satisfy that abstract blocking-queue specification.

## Observable Interface

Expose exactly:

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `buffer`, `waitSetC`, `waitSetP`
- Actions: `NotifyOther(ws)`, `Wait(ws, t)`, `Put(t, d)`, `Get(t)`
- State and behavior operators: `RunningThreads`, `TypeInv`, `Init`, `Next`,
  `Spec`
- Derived refinement operators: `A`, the instance of the abstract
  `BlockingQueue` with its single wait set mapped to
  the union of `waitSetC` and `waitSetP`, and `ASpec`, which equals that
  instance's abstract specification

Names and parameter order are exact. `NotifyOther`, `Wait`, `Put`, and `Get`
are actions; `RunningThreads`, `TypeInv`, `A`, and `ASpec` are derived
operators.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Auxiliary state and helper operators are allowed, but preserve the observable
interface exactly.

## Source record
This prompt paraphrases the pinned upstream
[split-waitset queue model](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueueSplit.tla),
[abstract queue model](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.tla),
and [software-unit design document](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.swud.md).
