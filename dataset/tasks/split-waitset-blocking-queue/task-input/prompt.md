# Natural-language formalization task

## Model

Model a bounded first-in-first-out blocking queue with nonempty disjoint sets
`Producers` and `Consumers` and positive capacity `BufCapacity`. The
implementation maintains separate producer and consumer wait sets and refines
an abstract queue with one combined wait set.

## State

`V1` is a sequence of producer identifiers used as data items.
`V3` contains blocked producers and `V2` contains blocked
consumers. Initially the buffer and both wait sets are empty.
`O3` contains all producer and consumer identifiers absent from
the union of the wait sets.

## Shared-memory interaction

When passed a wait set, notification either leaves an empty set unchanged or
nondeterministically removes one member. Waiting adds the acting thread to its
own side's wait set without changing the buffer.

A producer not already in `V3` appends its data when the buffer has
space and may wake one consumer; when full, it joins `V3`. A consumer
not already in `V2` removes the buffer head when nonempty and may wake
one producer; when empty, it joins `V2`.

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
`BufCapacity`, a producer-only `V3`, and a consumer-only `V2`.
For refinement, the abstract queue observes the same `V1` and maps its
single wait set to the union of the two concrete wait sets. The exposed
behavior must satisfy that abstract blocking-queue specification.

## Observable Interface

Expose exactly:

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `V1`, `V2`, `V3`
- Actions: `O2(ws)`, `O5(ws, t)`, `A2(t, d)`, `A1(t)`
- State and behavior operators: `O3`, `O4`, `Init`, `Next`,
  `Spec`
- Derived refinement operators: `A`, the instance of the abstract
  `BlockingQueue` with its single wait set mapped to
  the union of `V2` and `V3`, and `O1`, which equals that
  instance's abstract specification

Names and parameter order are exact. `O2`, `O5`, `A2`, and `A1`
are actions; `O3`, `O4`, `A`, and `O1` are derived
operators.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Auxiliary state and helper operators are allowed, but preserve the observable
interface exactly.
