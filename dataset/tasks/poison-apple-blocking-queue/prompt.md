# Natural-language formalization task

## Model

Model the poison-apple termination variant of a bounded FIFO queue shared by
disjoint nonempty producers and consumers. Each producer sends one
poison-apple slice for every consumer as it shuts down. A consumer terminates
after consuming one slice from every producer.

## State

`buffer` contains ordinary producer values and poison slices. `waitSet`
contains blocked threads. `prod[p]` counts the slices producer `p` still has
to send; `cons[c]` counts the slices consumer `c` still must consume.
Initially the queue and waiting set are empty, every producer owes one slice
per consumer, and every consumer awaits one slice per producer.

## Communication

Atomic queue operations provide FIFO communication. A successful put wakes
one waiting consumer and a successful get wakes one waiting producer.
Notification selection is nondeterministic.

## Transitions

An active producer may enqueue ordinary work without changing its remaining
slice count or enqueue a poison slice and decrement that count. A full queue
blocks it. An active consumer removes the head of a nonempty queue; ordinary
work leaves its slice count unchanged, while poison decrements it. An empty
queue blocks it. Threads with zero remaining counts take no further queue
steps. `Next` interleaves producer and consumer actions.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the source
`Next`.

## Faults

There are no crashes, spurious wakeups, element loss, or external janitor.
Termination is decentralized and therefore requires producers and consumers
to know the cardinality of the opposite role.

## Fairness

`Spec` weakly fairly schedules every producer and consumer queue action.
`SSpec` weakly fairly schedules consumers and strongly fairly schedules each
producer's slice-sending progress, forcing all producers eventually to finish
their poison obligations.

## Properties

The type invariant bounds queue contents, capacity, waiting threads, and all
slice counters. The system is deadlock-free. After global termination the
queue is empty. Once every producer is inactive, all consumers eventually
become permanently inactive; under `SSpec`, producers eventually remain
inactive.

## Observable Interface

- Constants: `Producers`, `Consumers`, `BufCapacity`, `Poison`
- Variables: `prod`, `cons`, `buffer`, `waitSet`
- Queue actions: `Put(t, d)`, `Get(t)`
- Candidate semantic entry points: `Init`, `Next`
- Initialization/transition/specification operators: `Init`, `Next`, `Spec`, `SSpec`
- Property operators: `TypeInv`, `NoDeadlock`, `QueueEmpty`,
  `GlobalTermination`, `Terminates`
- Upstream checker entry points: `SPECIFICATION SSpec`

Preserve this legacy observable API exactly. Auxiliary state and helper
operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned
[poison-apple queue module](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueuePoisonApple.tla),
[repository termination history](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/README.md),
and [software-unit description](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.swud.md).
