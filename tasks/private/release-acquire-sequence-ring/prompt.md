# Bounded release/acquire sequence ring

## Model

`Producers` and `Consumers` are finite, nonempty, disjoint sets. `Size` and
`MaxSeq` are positive integers. Ring indices are `0..Size-1`, bounded sequence
numbers are `0..MaxSeq-1`, and `-1` is the initial empty sentinel.

The memory model abstracts C11 release/acquire publication. An ordinary cell
store first enters its producer's FIFO buffer. `FlushRelease` removes only the
oldest buffered store and atomically makes that cell value and its release
publication marker globally visible. An acquire read that observes the marker
must observe the matching cell value. Buffers of different producers may
flush in either order. There are no relaxed reads of the cells.

## State

Define `Participants == Producers \cup Consumers`, `Indices == 0..(Size-1)`,
`Sequences == 0..(MaxSeq-1)`, and
`Phases == {"idle", "buffered", "draining", "reading"}`.

Expose exactly:

- `slots \in [Indices -> -1..(MaxSeq-1)]`;
- `slotReaders \in [Indices -> SUBSET Consumers]`;
- `nextSeq \in 0..MaxSeq`;
- `claimed \in [Producers -> -1..(MaxSeq-1)]`;
- `writeBuffer \in [Producers -> Seq(Sequences)]`;
- `cursor \in [Consumers -> -1..(MaxSeq-1)]`;
- `phase \in [Participants -> Phases]`;
- `consumed \in [Consumers -> Seq(Sequences)]`; and
- `publishedSeq \in SUBSET Sequences`.

Initially slots, claims, and cursors are `-1`; buffers, reader sets, histories,
and publication history are empty; `nextSeq` is zero; and all phases are
`idle`.

## Transitions

`BeginWrite(writer)` requires an idle producer, an empty local buffer, a
remaining sequence, and ring backpressure: every consumer cursor is at least
`nextSeq-Size`. It claims and increments `nextSeq`, then enters `buffered`.
It does not change the globally visible slot.

`BufferWrite(writer)` appends that producer's claim to its empty FIFO and
enters `draining`. `FlushRelease(writer)` removes the FIFO head. The matching
slot must have no active reader. It atomically writes the sequence into the
global cell and adds it to `publishedSeq`. `FinishWrite(writer)` requires a
draining producer with an empty buffer and returns it to `idle`.

`BeginRead(reader)` requires an idle consumer. Its next sequence must have
been claimed and release-published, and the matching global slot must contain
that exact sequence. It adds the consumer to the slot reader set, appends the
sequence to `consumed[reader]`, and enters `reading`. `EndRead(reader)` removes
that reader, advances its cursor by one, and returns it to `idle`.

No other transition is allowed. In particular, claiming is not a store,
buffering is not publication, a release cannot overtake an earlier store in
the same producer buffer, and an acquire cannot read an unpublished or stale
cell. Later sequences from another producer may release before an earlier
publication gap closes, but consumers remain in order.

## Fairness

Use weak fairness for every begun producer continuation (`BufferWrite` and
`FinishWrite`) and both consumer continuations. Use strong fairness for each
producer's `FlushRelease`, because a temporarily occupied ring cell may make a
release intermittently enabled. Starting a write or read is not fair.

## Properties

`Safety` includes exact types, phase/buffer coherence, absence of cell
overwrite while acquired, exact histories `<<0,1,...>>`, and phase-sensitive
cursor alignment. `Liveness` requires each begun producer operation and each
nonempty producer buffer eventually to complete, and requires every contiguous
published prefix eventually to appear in every consumer history.

`StateConstraint` bounds only `nextSeq <= MaxSeq`. Candidate-authored
properties are diagnostic; hidden evaluator properties are authoritative.

## Observable interface and deliverables

Expose the nine variables and six parameterized actions named above, plus
`Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and `StateConstraint`.
Auxiliary state is allowed. Submit `Solution.tla`, `Solution.cfg`, and
`submission.json`. Direct TLA+ and genuine PlusCal are accepted.
