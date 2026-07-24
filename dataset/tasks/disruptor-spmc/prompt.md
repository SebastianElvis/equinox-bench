# Natural-language formalization task

## Model

Model a single-producer, multicast-consumer Disruptor ring buffer. `Writers`
and `Readers` are nonempty finite thread sets, with one producer intended.
`Size` is a positive ring size, `MaxPublished` is a positive sequence bound,
and `NULL` is distinct from integer event values. Each slot stores a value plus
the sets of readers and writers currently accessing it.

## State

`ringbuffer` contains slot values and access sets. `published` is the
producer's last published sequence. `read` is each consumer's last completed
sequence. `consumed` records, per consumer, the values read in order. `pc`
places each thread in `"Advance"` or `"Access"`.

Initially every slot is null with no accessors, all sequence cursors are -1,
consumption histories are empty, and all threads are advancing.

## Shared-memory interaction

The producer may begin writing its next sequence only when the slowest
consumer is no more than one ring revolution behind. A consumer may begin its
next read only after that sequence is published. Begin and end are separate
atomic steps so overlapping access can be detected. Sequence numbers wrap to
slots modulo `Size`.

## Transitions

- `BeginWrite(writer)` computes `published + 1`, checks capacity against the
  minimum reader cursor, changes the writer to Access, registers it on the
  corresponding slot, and writes the sequence number as the value.
- `EndWrite(writer)` unregisters the writer, returns it to Advance, and
  advances `published`.
- `BeginRead(reader)` requires the reader's next sequence to be published,
  changes it to Access, registers it on the slot, and appends the slot value to
  that reader's `consumed` history.
- `EndRead(reader)` unregisters the reader, returns it to Advance, and advances
  that reader's cursor.

## Faults

There are no faults. The model deliberately exposes data races if multiple
producers are supplied.

## Fairness

Require weak fairness for both consumer actions, separately for every reader.
Producer actions are not fair.

## Properties

`StateConstraint` bounds publication. `TypeOk` checks the ring and cursor
domains. `NoDataRaces` forbids simultaneous reader/writer access and multiple
writers per slot. `Liveliness` requires every consumer eventually to have read
every published sequence in order.

## Observable Interface

Expose exactly:

- Constants: `MaxPublished`, `Writers`, `Readers`, `Size`, `NULL`
- Variables: `ringbuffer`, `published`, `read`, `pc`, `consumed`
- Actions: `BeginWrite(writer)`, `EndWrite(writer)`, `BeginRead(reader)`,
  `EndRead(reader)`
- Operators: `Init`, `Next`, `Fairness`, `Spec`, `StateConstraint`, `TypeOk`,
  `NoDataRaces`, `Liveliness`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[SPMC Disruptor model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_SPMC.tla),
[ring-buffer abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/RingBuffer.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md).
