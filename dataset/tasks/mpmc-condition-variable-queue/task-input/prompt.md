# Natural-language formalization task

## Model

Model a fixed-size, multi-producer, multi-consumer queue. Producers append one
anonymous item. Consumers remove the oldest item. A single shared wait set
records blocked threads. A successful queue operation may wake one blocked
thread from the opposite group.

## State

Expose `V1` and `V2`.

`V1` is a finite sequence. Each produced item is the integer zero.
`V2` is a set of producer and consumer identifiers. Initially, the
buffer and wait set are empty.

The constants are `BUFFER_SIZE`, `PRODUCERS`, and `CONSUMERS`. `O1` is the
current buffer length.

## Shared-memory interaction

All threads use the same atomic buffer and wait set. A successful producer may
wake one consumer. A successful consumer may wake one producer.

## Transitions

Expose these exact source actions.

`A3(t)` adds thread `t` to `V2` and does not change the buffer.

`O3(g)` receives a group of thread identifiers. If no waiting thread is in
that group, it leaves the wait set unchanged. Otherwise it chooses one waiting
thread from the group and removes that thread from the wait set.

`A2(t)` has two cases. If the queue is not full, append zero and notify
the consumers. If the queue is full, add producer `t` to the wait set.

`A1(t)` has two cases. If the queue is not empty, remove its first item
and notify the producers. If the queue is empty, add consumer `t` to the wait
set.

`Next` may run `A2(p)` for a producer not in the wait set, run
`A1(c)` for a consumer not in the wait set, or stutter without changing
either variable.

## Faults

There are no failures, cancellation, timeouts, lost items, or spurious wakes.

## Fairness

The source adds no fairness condition. The explicit stuttering branch is part
of the model.

## Properties

`O4` says the wait set is not the complete set of producers and
consumers. `O2` says the current item count never exceeds the
capacity.

The exact source checker uses capacity one, producers `p1` and `p2`, and
consumer `c1`. It checks both invariants from `Init` through `Next`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BUFFER_SIZE`, `CONSUMERS`, `PRODUCERS`
- Variables: `V1`, `V2`
- Actions: `A1(t)`, `A2(t)`, `A3(t)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3(g)`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+. It must
support the public finite configuration and both configured
invariants.
