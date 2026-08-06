# Natural-language formalization task

## Model

Model a single-producer, multicast-consumer Disruptor ring buffer. `Writers`
and `Readers` are nonempty finite thread sets, with one producer intended.
`Size` is a positive ring size, `MaxPublished` is a positive sequence bound,
and `NULL` is distinct from integer event values. Each slot stores a value plus
the sets of readers and writers currently accessing it.

## State

`V5` contains slot values and access sets. `V3` is the
producer's last published sequence. `V4` is each consumer's last completed
sequence. `V1` records, per consumer, the values read in order. `V2`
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

- `A2(writer)` computes `V3 + 1`, checks capacity against the
  minimum reader cursor, changes the writer to Access, registers it on the
  corresponding slot, and writes the sequence number as the value.
- `A4(writer)` unregisters the writer, returns it to Advance, and
  advances `V3`.
- `A1(reader)` requires the reader's next sequence to be published,
  changes it to Access, registers it on the slot, and appends the slot value to
  that reader's `V1` history.
- `A3(reader)` unregisters the reader, returns it to Advance, and advances
  that reader's cursor.

## Faults

There are no faults. The model deliberately exposes data races if multiple
producers are supplied.

## Fairness

Require weak fairness for both consumer actions, separately for every reader.
Producer actions are not fair.

## Properties

`O8` bounds publication. `O10` checks the ring and cursor
domains. `O6` forbids simultaneous reader/writer access and multiple
writers per slot. `O4` requires every consumer eventually to have read
every published sequence in order.

## Observable Interface

Expose exactly:

- Constants: `MaxPublished`, `Writers`, `Readers`, `Size`, `NULL`
- Variables: `V5`, `V3`, `V4`, `V2`, `V1`
- Actions: `A2(writer)`, `A4(writer)`, `A1(reader)`,
  `A3(reader)`
- Operators: `Init`, `Next`, `O3`, `Spec`, `O8`, `O10`,
  `O6`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
