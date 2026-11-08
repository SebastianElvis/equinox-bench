# Natural-language formalization task

## Model

Model a multi-producer, multicast-consumer Disruptor ring buffer. `Writers`
and `Readers` are nonempty finite thread sets. `Size` and `MaxPublished` are
positive bounds, and `NULL` is distinct from integer event values. The ring
has slots `0` through `Size - 1`. For each slot, the ring records a value and
the reader/writer sets currently accessing it.

## State

`V7` is the instrumented ring. It is a record with fields `"slots"`,
`"readers"`, and `"writers"`. Each field is a function on the slot indices.
`"slots"` maps a slot to its value, `"readers"` maps a slot to the set of
readers that access it, and `"writers"` maps a slot to the set of writers that
access it. Sequence number `s` uses slot `s % Size`. `V3` is the shared claim
counter and `V1` is each producer's current claim. `V5`
stores one Boolean per slot whose polarity alternates each ring revolution.
`V6` is each consumer's completed cursor, `V2` its ordered history,
and `V4` places every producer and consumer in `"Advance"` or `"Access"`.

Initially the next claim is zero, claims and reader cursors are -1, all
publication bits are false, histories are empty, and threads are advancing.
Initially every slot holds `NULL` and has empty reader and writer sets.

## Shared-memory interaction

Producers atomically claim distinct sequence numbers before publishing. They
cannot overtake the slowest reader by a full ring. Publication bits encode the
parity of the sequence's ring revolution. Consumers read only the contiguous
published prefix: a later published producer must not make a gap readable.

## Transitions

- `A2(writer)` checks capacity for `V3`, assigns that
  sequence to the writer, increments the shared claim counter, changes the
  writer to Access, registers it on the wrapped slot, and writes the sequence
  number as the event value.
- `A4(writer)` unregisters the writer, returns it to Advance, and flips
  the publication bit for the writer's claimed sequence.
- `A1(reader)` requires its next sequence's parity bit to indicate
  publication, enters Access, registers the reader, and appends the slot value
  to its history.
- `A3(reader)` unregisters the reader, returns it to Advance, and advances
  its cursor.

`O3` forms a candidate set from one less than the minimum claim and all
producer claims. It chooses a member for which publication implies that no
producer has published the next sequence.

## Faults

There are no failures, lost events, or dynamic participants.

## Fairness

Require weak fairness for both consumer actions, separately for every reader.
Producer actions are not fair.

## Properties

`O1` and `O2` are the strings `"Access"` and `"Advance"`. `O4` is the
reader-action fairness formula. `O5(sequence)` tests the parity bit for the
ring revolution. `O7` and `O8` choose minimum producer and reader cursors.
`O10(sequence)` flips its slot's publication bit. `O11(f)` returns the range
of `f`. `O13(t, from, to)` changes `V4[t]` from `from` to `to`.
`O15(A, B)` equals `A = ~B`. `O12` bounds claims. `O9` forbids
reader/writer overlap and multiple writers on a slot. `O14` checks all
domains. `O6` requires every consumer eventually always to have consumed
every sequence selected by `O3`, in sequence order.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxPublished`, `NULL`, `Readers`, `Size`, `Writers`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`
- Actions: `A1(reader)`, `A2(writer)`, `A3(reader)`, `A4(writer)`
- Operators: `Init`, `Next`, `O1`, `O10(sequence)`, `O11(f)`, `O12`, `O13(t, from, to)`, `O14`, `O15(A, B)`, `O2`, `O3`, `O4`, `O5(sequence)`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
