# Natural-language formalization task

## Model

Model a fixed-size, multi-producer, multi-consumer queue. Producers append one
anonymous item. Consumers remove the oldest item. A single shared wait set
records blocked threads. A successful queue operation may wake one blocked
thread from the opposite group.

## State

Expose `buffer` and `wait_set`.

`buffer` is a finite sequence. Each produced item is the integer zero.
`wait_set` is a set of producer and consumer identifiers. Initially, the
buffer and wait set are empty.

The constants are `BUFFER_SIZE`, `PRODUCERS`, and `CONSUMERS`. `Count` is the
current buffer length.

## Shared-memory interaction

All threads use the same atomic buffer and wait set. A successful producer may
wake one consumer. A successful consumer may wake one producer.

## Transitions

Expose these exact source actions.

`Wait(t)` adds thread `t` to `wait_set` and does not change the buffer.

`Notify(g)` receives a group of thread identifiers. If no waiting thread is in
that group, it leaves the wait set unchanged. Otherwise it chooses one waiting
thread from the group and removes that thread from the wait set.

`Produce(t)` has two cases. If the queue is not full, append zero and notify
the consumers. If the queue is full, add producer `t` to the wait set.

`Consume(t)` has two cases. If the queue is not empty, remove its first item
and notify the producers. If the queue is empty, add consumer `t` to the wait
set.

`Next` may run `Produce(p)` for a producer not in the wait set, run
`Consume(c)` for a consumer not in the wait set, or stutter without changing
either variable.

## Faults

There are no failures, cancellation, timeouts, lost items, or spurious wakes.

## Fairness

The source adds no fairness condition. The explicit stuttering branch is part
of the model.

## Properties

`SomeOneIsActive` says the wait set is not the complete set of producers and
consumers. `NoBufferOverflow` says the current item count never exceeds the
capacity.

The exact upstream checker uses capacity one, producers `p1` and `p2`, and
consumer `c1`. It checks both invariants from `Init` through `Next`.

## Observable interface

Expose exactly these source names:

- Constants: `BUFFER_SIZE`, `PRODUCERS`, `CONSUMERS`
- Variables: `buffer`, `wait_set`
- Actions: `Wait(t)`, `Notify(g)`, `Produce(t)`, `Consume(t)`
- Operators: `Count`, `Init`, `Next`, `SomeOneIsActive`,
  `NoBufferOverflow`

Do not rename or omit these names. You may add helper operators and auxiliary
variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact upstream finite configuration and both configured
invariants.

## Source record
This prompt paraphrases the pinned
[queue model](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/tlaplus/09-mpmc-queue-v2-solution/queue.tla),
[configuration](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/tlaplus/09-mpmc-queue-v2-solution/queue.cfg),
and [queue documentation](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/mpmc-queue/README.md).
