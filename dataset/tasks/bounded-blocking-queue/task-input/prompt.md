# Natural-language formalization task

## Model

Model a bounded FIFO queue shared by disjoint, nonempty sets `Producers` and
`Consumers`, with positive capacity `BufCapacity`. Producers enqueue their
identities as data and consumers dequeue the oldest value.

## State

`V1` is the queue sequence and `V2` contains blocked threads.
Initially the queue and waiting set are empty. A thread outside `V2` is
running.

## Communication

Threads communicate through atomic queue operations and a condition-style
waiting set. A successful enqueue may notify one waiting consumer; a
successful dequeue may notify one waiting producer.

## Transitions

A running producer enqueues when the buffer is not full; otherwise it joins
`V2`. A running consumer removes the head when the buffer is nonempty;
otherwise it joins `V2`. Successful opposite-side activity removes one
nondeterministically selected blocked thread of the appropriate role.
`Next` interleaves producer and consumer operations.

The exact source action/helper signatures are `O6(Others)`,
`O11(t)`, `A2(t, d)`, and `A1(t)`. In `Next`, a producer `p` executes
`A2(p, p)`, so the enqueued data argument is the acting producer identifier.

## Faults

There are no crashes, spurious wakeups, lost queue elements, or weak-memory
effects. Notification chooses at most one eligible waiter and need not be
FIFO.

## Fairness

`O1` weakly fairly schedules each producer enqueue and each consumer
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
- Variables: `V1`, `V2`
- Actions: `O6(Others)`, `O11(t)`, `A2(t, d)`, `A1(t)`
- Initialization/transition/specification operators: `Init`, `Next`, `O1`
- source checker entry points: `SPECIFICATION O1`

Preserve this legacy observable API exactly. Auxiliary state and helper
operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
