# Natural-language formalization task

## Model

Model a bounded Disruptor ring buffer with a single producer in `Writers`,
multiple multicast consumers in `Readers`, `Size` slots, and publication
bounded by `MaxPublished`. The producer publishes consecutive sequence
numbers as values. `NULL` is not a published value.

## State

`ringbuffer` contains slot values and the active reader/writer sets for each
slot. `published` is the producer's last completed sequence. `read[reader]`
is each consumer's last completed sequence. `pc` places each thread in
`Access` or `Advance`; `consumed[reader]` records that reader's observed
values.

Initially all slots contain `NULL`, no accesses are active, the publication
and reader cursors are minus one, histories are empty, and all threads are
ready to advance.

## Communication

Threads communicate through shared ring slots and cursors. Sequence numbers
map cyclically to slots. Reads and writes have distinct begin and end steps so
the model can detect overlapping access.

## Transitions

- `BeginWrite(writer)` starts writing the next sequence only when that slot
  is no more than one full ring ahead of the slowest reader. It marks the
  producer as accessing the slot and writes the next sequence value.
- `EndWrite(writer)` releases the write access and advances `published`.
- `BeginRead(reader)` starts access to the reader's next sequence only after
  it is published, marks the slot as read, and appends the slot value to that
  reader's history.
- `EndRead(reader)` releases the access and advances that reader's cursor.
  `Next` interleaves any enabled producer or consumer step.

## Faults

There are no crashes, message faults, or weak-memory behaviors. Scheduling is
nondeterministic. Although the official checker supplies one writer, the
state machine must retain the specified writer-set interface so an
out-of-scope multiwriter configuration can expose the expected race.

## Fairness

`Fairness` weakly fairly schedules both read steps for every reader. Producer
steps have no explicit fairness. `Spec` adds this fairness to the stuttering
state machine.

## Properties

`NoDataRaces` forbids simultaneous read/write access to a slot and multiple
writers on a slot. `TypeOk` types the ring, cursors, control state, and
histories. `StateConstraint` bounds the published cursor. `Liveliness`
requires every reader eventually to have permanently consumed every
published bounded value in order.

## Observable Interface

- Constants: `MaxPublished, Writers, Readers, Size, NULL`
- Variables: `ringbuffer, published, read, pc, consumed`
- Required actions: `Transition(t, from, to), BeginWrite(writer),
  EndWrite(writer), BeginRead(reader), EndRead(reader)`
- Required operators: `Access, Advance, Range(f), MinReadSequence, Init,
  Next, Fairness, Spec, StateConstraint, TypeOk, NoDataRaces, Liveliness`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[Apalache wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/APDisruptor_SPMC.tla),
[SPMC protocol](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_SPMC.tla),
[ring-buffer abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/RingBuffer.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md).
