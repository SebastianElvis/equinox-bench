# Natural-language formalization task

## Model

Model a bounded Disruptor ring buffer with multiple producer threads
`Writers`, multiple multicast consumer threads `Readers`, `Size` slots, and
at most `MaxPublished` claimed events. Producers publish their sequence number
as the slot value. `NULL` is not a published value.

## State

`ringbuffer` contains the slot values and, for every slot, the sets of active
readers and writers. `next_sequence` is the shared claim counter;
`claimed_sequence[writer]` is each producer's claim. `published` stores a
per-slot parity bit identifying the publication round. `read[reader]` is each
consumer cursor. `pc` places every thread in `Access` or `Advance`, and
`consumed[reader]` records the values observed by each reader.

Initially slots contain `NULL`, no slot is being accessed, the next sequence
is zero, producer claims and reader cursors are minus one, publication bits
are false, histories are empty, and every thread is ready to advance.

## Communication

Threads communicate only through the shared ring buffer and cursor metadata.
Sequence numbers map cyclically to slots. Slot access is split into begin and
end steps so overlapping readers and writers are observable.

## Transitions

- `BeginWrite(writer)` atomically claims `next_sequence` when its slot is no
  more than one ring cycle ahead of the slowest reader, advances the shared
  claim counter, marks the producer as accessing that slot, and writes the
  claimed sequence value.
- `EndWrite(writer)` ends the slot write and flips the slot's publication
  parity for the claimed sequence.
- `AvailablePublishedSequence` identifies the greatest contiguous published
  prefix: a later producer may finish while an earlier claimed sequence is
  still unpublished, but readers cannot cross that gap.
- `BeginRead(reader)` may access only the reader's next published sequence.
  It records the current slot value in that reader's history and marks the
  slot as being read. `EndRead(reader)` releases the slot and advances the
  reader cursor.
- `Next` interleaves any enabled producer or consumer step.

## Faults

There are no crashes, message faults, or weak-memory behaviors. Scheduling is
nondeterministic. The model must expose unsafe overlap as a data race rather
than silently serializing slot accesses.

## Fairness

`Fairness` weakly fairly schedules both read steps for every reader. Producer
steps have no explicit fairness. `Spec` combines initialization, stuttering
next-state behavior, and this reader fairness.

## Properties

`NoDataRaces` requires no slot to be read while written and at most one writer
per slot. `TypeOk` types all buffer, cursor, publication, control, and history
state. `StateConstraint` bounds claims by `MaxPublished`. `Liveliness`
requires every reader eventually to have permanently consumed every value in
the available published prefix in sequence order.

## Observable Interface

- Constants: `MaxPublished, Writers, Readers, Size, NULL`
- Variables: `ringbuffer, next_sequence, claimed_sequence, published, read,
  pc, consumed`
- Required actions: `Transition(t, from, to), Publish(sequence),
  BeginWrite(writer), EndWrite(writer), BeginRead(reader), EndRead(reader)`
- Required operators: `Access, Advance, Range(f), MinReadSequence,
  MinClaimedSequence, IsPublished(sequence), AvailablePublishedSequence,
  Init, Next, Fairness, Spec, StateConstraint, NoDataRaces, TypeOk,
  Liveliness`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[Apalache wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/APDisruptor_MPMC.tla),
[MPMC protocol](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_MPMC.tla),
[ring-buffer abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/RingBuffer.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md).
