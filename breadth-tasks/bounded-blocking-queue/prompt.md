# Natural-language formalization task

## Model

Model a bounded FIFO queue shared by disjoint, nonempty sets `Producers` and
`Consumers`, with positive capacity `BufCapacity`. Producers enqueue their
identities as data and consumers dequeue the oldest value.

## State

`buffer` is the queue sequence and `waitSet` contains blocked threads.
Initially the queue and waiting set are empty. A thread outside `waitSet` is
running.

## Communication

Threads communicate through atomic queue operations and a condition-style
waiting set. A successful enqueue may notify one waiting consumer; a
successful dequeue may notify one waiting producer.

## Transitions

A running producer enqueues when the buffer is not full; otherwise it joins
`waitSet`. A running consumer removes the head when the buffer is nonempty;
otherwise it joins `waitSet`. Successful opposite-side activity removes one
nondeterministically selected blocked thread of the appropriate role.
`Next` interleaves producer and consumer operations.

The exact source action/helper signatures are `NotifyOther(Others)`,
`Wait(t)`, `Put(t, d)`, and `Get(t)`. In `Next`, a producer `p` executes
`Put(p, p)`, so the enqueued data argument is the acting producer identifier.

## Faults

There are no crashes, spurious wakeups, lost queue elements, or weak-memory
effects. Notification chooses at most one eligible waiter and need not be
FIFO.

## Fairness

`FairSpec` weakly fairly schedules each producer enqueue and each consumer
dequeue. It also strongly fairly requires repeated opposite-side operations
to notify every waiting thread, ruling out starvation despite
nondeterministic notification.

## Properties

The queue remains a bounded sequence of producer values and the waiting set
contains only known threads. Not all producers and consumers may be waiting
simultaneously. The documented starvation property requires every producer
and consumer operation to recur.

## Observable Interface

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `buffer`, `waitSet`
- Actions/helpers: `NotifyOther(Others)`, `Wait(t)`, `Put(t, d)`, `Get(t)`
- Initialization/transition/specification operators: `Init`, `Next`, `FairSpec`
- Upstream checker entry points: `SPECIFICATION FairSpec`

Preserve this legacy observable API exactly. Auxiliary state and helper
operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Provenance

Grounded in the pinned
[queue module](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.tla),
[repository tutorial](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/README.md),
and [software-unit description](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.swud.md).
