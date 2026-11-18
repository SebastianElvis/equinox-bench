# Natural-language formalization task

## Model

Model a single-producer, multicast-consumer ring buffer. `Writers`
and `Readers` are nonempty finite thread sets, with one producer intended.
`Size` is a positive ring size, `MaxPublished` is a positive sequence bound,
and `NULL` is distinct from integer event values. Each slot stores a value plus
the sets of readers and writers currently accessing it.

## State

`V5` contains slot values and access sets. `V5` is one record with exactly
the fields `"slots"`, `"readers"`, and `"writers"`. Each field is a function
with the domain `0 .. Size - 1` of slot indices. The `"slots"` field maps each
slot index to the slot value or `NULL`. The `"readers"` field maps each slot
index to the set of readers that access the slot. The `"writers"` field maps
each slot index to the set of writers that access the slot. `V3` is the
producer's last published sequence, as one integer. `V4` maps each reader to
its last completed sequence. `V1` maps each reader to the sequence of values
that the reader read, in order. `V2` maps every writer and every reader to
`"Advance"` or `"Access"`.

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

`O1` and `O2` are the strings `"Access"` and `"Advance"`. `O5` chooses
the minimum value in the range of `V4`, and `O7(f)` returns the range of
`f`. `O9(t, from, to)` requires `V2[t] = from` and changes it to `to`.
`O3` is the reader-action fairness formula. `O8` bounds publication. `O10`
checks the ring and cursor domains. `O6` forbids simultaneous reader/writer
access and multiple writers per slot. `O4` requires every consumer eventually
to have read every published sequence in order.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxPublished`, `NULL`, `Readers`, `Size`, `Writers`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1(reader)`, `A2(writer)`, `A3(reader)`, `A4(writer)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7(f)`, `O8`, `O9(t, from, to)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
