# Natural-language formalization task

## Model

Model a multi-producer, multicast-consumer Disruptor ring buffer. `Writers`
and `Readers` are nonempty finite thread sets. `Size` and `MaxPublished` are
positive bounds, and `NULL` is distinct from integer event values. Each ring
slot stores a value and the reader/writer sets currently accessing it.

## State

`ringbuffer` is the instrumented ring. `next_sequence` is the shared claim
counter and `claimed_sequence` is each producer's current claim. `published`
stores one Boolean per slot whose polarity alternates each ring revolution.
`read` is each consumer's completed cursor, `consumed` its ordered history,
and `pc` places every producer and consumer in `"Advance"` or `"Access"`.

Initially the next claim is zero, claims and reader cursors are -1, all
publication bits are false, histories are empty, and threads are advancing.

## Shared-memory interaction

Producers atomically claim distinct sequence numbers before publishing. They
cannot overtake the slowest reader by a full ring. Publication bits encode the
parity of the sequence's ring revolution. Consumers read only the contiguous
published prefix: a later published producer must not make a gap readable.

## Transitions

- `BeginWrite(writer)` checks capacity for `next_sequence`, assigns that
  sequence to the writer, increments the shared claim counter, changes the
  writer to Access, registers it on the wrapped slot, and writes the sequence
  number as the event value.
- `EndWrite(writer)` unregisters the writer, returns it to Advance, and flips
  the publication bit for the writer's claimed sequence.
- `BeginRead(reader)` requires its next sequence's parity bit to indicate
  publication, enters Access, registers the reader, and appends the slot value
  to its history.
- `EndRead(reader)` unregisters the reader, returns it to Advance, and advances
  its cursor.

`AvailablePublishedSequence` identifies the highest contiguous readable
sequence from the minimum claim and publication state, so an out-of-order
publication cannot skip a hole.

## Faults

There are no failures, lost events, or dynamic participants.

## Fairness

Require weak fairness for both consumer actions, separately for every reader.
Producer actions are not fair.

## Properties

`StateConstraint` bounds claims. `NoDataRaces` forbids reader/writer overlap
and multiple writers on a slot. `TypeOk` checks all domains. `Liveliness`
requires every consumer eventually always to have consumed every sequence in
the available contiguous prefix, in sequence order.

## Observable Interface

Expose exactly:

- Constants: `MaxPublished`, `Writers`, `Readers`, `Size`, `NULL`
- Variables: `ringbuffer`, `next_sequence`, `claimed_sequence`, `published`,
  `read`, `pc`, `consumed`
- Actions: `BeginWrite(writer)`, `EndWrite(writer)`, `BeginRead(reader)`,
  `EndRead(reader)`
- Operators: `IsPublished(sequence)`, `AvailablePublishedSequence`, `Init`,
  `Next`, `Fairness`, `Spec`, `StateConstraint`, `NoDataRaces`, `TypeOk`,
  `Liveliness`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[MPMC Disruptor model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_MPMC.tla),
[ring-buffer abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/RingBuffer.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md).
