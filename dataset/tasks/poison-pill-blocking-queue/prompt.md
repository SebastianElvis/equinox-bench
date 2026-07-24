# Natural-language formalization task

## Model

Model the poison-pill termination variant of a bounded FIFO queue. Nonempty
active subsets of supplied producer and consumer universes and a positive
capacity are chosen at initialization and remain fixed.

## State

`B`, `P`, and `C` are behavior-constant capacity, producer set, and consumer
set. `buffer` contains producer values or a distinguished poison value;
`waitSet` contains blocked threads; `prod` and `cons` are the currently active
producers and consumers. Initially all selected threads are active and the
queue and waiting set are empty.

## Communication

Atomic queue operations provide FIFO communication. A successful operation
may notify one waiting thread of the opposite role. Poison travels through
the same bounded queue as ordinary work.

## Transitions

An active producer may enqueue its identity when space exists or wait when
the queue is full, and may terminate while not blocked. An active consumer
dequeues the head or waits on an empty queue; consuming poison removes that
consumer from `cons`. After `prod` becomes empty, dedicated `Cleanup` steps
enqueue poison values for remaining consumers using a fixed producer as the
janitor. `Next` interleaves puts, gets, producer termination, and cleanup
while preserving `B`, `P`, and `C`.

The candidate `Init` must admit the source `Init` initial states, and the
candidate `Next` must implement the source `Next` transition relation.

## Faults

There are no crashes beyond modeled voluntary producer and poison-triggered
consumer termination, no spurious wakeups, and no queue loss. Coordination
between the last producer and the cleanup mechanism is intentionally
abstracted as an atomic guard.

## Fairness

`Spec` permits stuttering and weakly fairly schedules the aggregate `Next`
action.

## Properties

The type invariant bounds selected constants, queue contents and length,
waiting threads, and active sets. The queue is not globally deadlocked and is
empty after complete termination. Once all producers terminate, every
consumer must eventually be permanently terminated. The poison mechanism
refines the ordinary bounded queue after poison values are hidden.

## Observable Interface

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `B`, `P`, `C`, `buffer`, `waitSet`, `prod`, `cons`
- Candidate semantic entry points: `Init`, `Next`
- Other initialization/specification operators: `ConstInit`, `Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

Preserve this legacy observable API exactly. Auxiliary state and helper
operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned
[poison-pill queue module](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueuePoisonPill.tla),
[ordinary queue abstraction](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.tla),
[repository termination history](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/README.md),
and [software-unit description](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.swud.md).
