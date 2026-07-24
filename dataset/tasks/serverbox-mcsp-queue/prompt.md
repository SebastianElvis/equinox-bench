# Natural-language formalization task

## Model

Model a semi-lock-free queue with one producer and a finite nonempty set of
consumers. The queue is an unbounded list of bounded blocks. The producer uses
the newest block. Consumers use the oldest block to which they are attached.
Normal operations inside a block are lock-free. The mutex is used only to add
a block or move a consumer to a later block.

The producer must send exactly `Count` numbered values. Each block has
`BlockSize` usable entries plus one boundary entry. `NULL` marks the visible
end of a block. `GARBAGE` marks storage that has not been made safe for a
consumer to observe.

## State

`Queue` is a sequence of block records. Each block stores its data, write,
read, and flush indexes, and an optional pending value. `QueueSize` is the
separately maintained number of visible queued items. `LockCount` is the mutex
ownership count.

`ProducerState` records the producer phase. `PendingCount` counts values
written but not yet published. `SentCount` and `RecvCount` count sent and
received values. `Consumers` maps each consumer to its phase, current block,
and optional saved read index.

Initially there is one empty block, all counters are zero, the mutex is free,
the producer is idle, and every consumer is idle at the first block.

## Communication

The producer may publish one value directly or accumulate several pending
values and flush them together. One `NULL` entry must remain between visible
consumer data and unpublished producer data. Publishing updates the visible
queue count and the block indexes in the atomic phases defined below.

Each consumer reads the current block read index, observes the indexed value,
and then atomically claims the value only if the block read index is unchanged.
The consumer that succeeds increments `RecvCount`, decrements `QueueSize`, and
advances the block read index. The received sequence number must match the new
receive count.

## Transitions

Keep the exact source action boundaries.

- `Push` performs a normal push in start, prepare, and end phases.
- `PushPending` writes one unpublished value without an atomic flush.
- `PushFlushBlock` publishes pending values in start, do, and end phases.
- `PushNextBlock` takes the mutex, appends a new empty block, and releases the
  mutex when the newest block is full and contains no pending value.
- `Pop(i)` saves a consumer read position, checks the value, and conditionally
  claims it.
- `PopNextBlock(i)` takes the mutex, moves a consumer to the next block when it
  exists, and releases the mutex.

`PushAny` chooses a producer operation. `PopAny(i)` chooses a consumer
operation. `Next` chooses either the producer or one consumer.

## Faults

Do not model crashes, cancellation, memory allocation failure, corrupted
values, weak memory, or mutex failure. Scheduling and read races are modeled
by nondeterministic interleaving of the source action phases.

## Fairness

`Spec` permits stuttering. It uses strong fairness for `PushAny` and weak
fairness for every consumer's `PopAny(i)` action.

## Properties

`QueueInvariant` keeps all block indexes within the boundary and keeps
`QueueSize` nonnegative. `ConsumerInvariant` keeps each consumer on an existing
block and prevents a saved consumer read from observing `GARBAGE`.
`LockInvariant` requires `LockCount` to be zero or one. `TotalInvariant` is
their conjunction.

`TerminalProperty` states that eventually and permanently all `Count` values
have been sent and received and the visible queue size is zero.

## Observable Interface

Expose exactly:

- Constants: `Count`, `BlockSize`, `NULL`, `GARBAGE`, `ConsumerIDs`
- Variables: `ProducerState`, `PendingCount`, `RecvCount`, `SentCount`,
  `Queue`, `QueueSize`, `LockCount`, `Consumers`
- Actions: `PushNextBlock`, `PushFlushBlock`, `Push`, `PushPending`, `Pop(i)`,
  `PopNextBlock(i)`, `PushAny`, `PopAny(i)`
- Operators: `Perms`, `Init`, `Next`, `Spec`, `TerminalProperty`,
  `QueueInvariant`, `ConsumerInvariant`, `LockInvariant`, `TotalInvariant`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.

## Source record
This task is grounded in the pinned Serverbox
[MCSPQueue model](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/MCSPQueue.tla),
[finite configuration](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/MCSPQueue.cfg), and
[production scheduler documentation](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/src/mg/sch/README.md#mcsp-queue).
