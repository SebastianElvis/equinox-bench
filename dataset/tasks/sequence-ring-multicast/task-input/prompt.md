# Bounded sequence-ring multicast

## Model

`Producers` and `Consumers` are finite, nonempty, disjoint sets. `Size` and
`MaxSeq` are positive integers. The ring indices are `0..Size-1`. Published
values are their globally assigned sequence numbers `0..MaxSeq-1`; `-1` is
the initial empty sentinel.

Each sequence maps to slot `sequence % Size`. Its wrap round is
`sequence \div Size`. A slot's Boolean publication marker is true for a
published even round and false for a published odd round. All markers start
false, so an uninitialized round-zero slot is not yet published; completing a
write flips the marker.

## State

Use these exact public aliases and TLA+ set expressions:

- `Participants == Producers \cup Consumers`;
- `Indices == 0..(Size - 1)`;
- `Sequences == 0..(MaxSeq - 1)`; and
- `Phases == {"advance", "access"}`.

The required observable variables have these exact types:

- `slots \in [Indices -> -1..(MaxSeq - 1)]`;
- `slotReaders \in [Indices -> SUBSET Consumers]`;
- `slotWriters \in [Indices -> SUBSET Producers]`;
- `nextSeq \in 0..MaxSeq`;
- `claimed \in [Producers -> -1..(MaxSeq - 1)]`;
- `publishedParity \in [Indices -> BOOLEAN]`;
- `cursor \in [Consumers -> -1..(MaxSeq - 1)]`;
- `phase \in [Participants -> Phases]`;
- `consumed \in [Consumers -> Seq(Sequences)]`; and
- `publishedSeq \in SUBSET Sequences`.

- `slots` stores the sequence value currently written in every ring slot.
- `slotReaders[i]` and `slotWriters[i]` track participants currently accessing
  slot `i`.
- `nextSeq` is the next globally claimable sequence.
- `claimed[w]` is producer `w`'s most recent claim.
- `publishedParity` stores the wrap-parity publication marker per slot.
- `cursor[r]` is the last sequence whose read was fully completed by `r`.
- `phase[a]` is `"advance"` between operations or `"access"` during the
  participant's split slot access.
- `consumed[r]` is the sequence of values read by `r`.
- `publishedSeq` is a monotone history of completed publications.

Initially slots, claims, and cursors are `-1`; access sets and publication
history are empty; parity markers are false; `nextSeq` is zero; histories are
empty sequences; and every phase is `"advance"`.

## Transitions

`BeginWrite(writer)` requires an advancing producer and `nextSeq < MaxSeq`.
Let `seq = nextSeq`, `index = seq % Size`, and let `minCursor` be the least
consumer cursor. Backpressure requires `minCursor >= seq - Size`. The target
slot must have no active reader or writer. Atomically:

- claim `seq` for `writer` and increment `nextSeq`;
- write `seq` into the slot;
- add `writer` to that slot's writer set;
- change the producer phase to `"access"`.

`EndWrite(writer)` requires an accessing producer still present in the writer
set for its claimed slot. It removes that access, flips the slot's publication
parity, adds the claimed sequence to `publishedSeq`, and returns the producer
to `"advance"`.

`BeginRead(reader)` requires an advancing consumer. Let
`seq = cursor[reader] + 1` and `index = seq % Size`. Require `seq < nextSeq`,
require the slot's parity to mark exactly `seq`'s wrap round as published, and
require no active writer on the slot. Atomically add the consumer to the
slot's reader set, append the stored slot value to its `consumed` history, and
change its phase to `"access"`.

`EndRead(reader)` requires an accessing consumer present in the reader set for
the slot of `cursor[reader] + 1`. It removes that access, advances the cursor
by one, and returns the consumer to `"advance"`.

`Next` existentially selects one instance of these four actions. Stuttering is
provided only by the temporal specification.

## Shared-memory interaction

Claims are globally unique because `BeginWrite` atomically increments
`nextSeq`. Producers may complete publications out of claim order. Consumers
read only their next sequence, so a published later sequence cannot bypass an
unpublished gap. A slot cannot be overwritten until every consumer has
advanced through the sequence one full ring behind. Active readers and writers
of the same slot never overlap.

## Faults

The model has no participant failures, message loss, or slot corruption.

## Fairness

Use weak fairness for each consumer's `BeginRead` and `EndRead`. Producer
actions have no fairness requirement.

## Properties

`Safety` includes type correctness, absence of overlapping reader/writer or
multiple-writer slot access, exact in-order histories
`consumed[r] = <<0, 1, ..., Len(consumed[r])-1>>`, and phase-sensitive cursor
alignment: in `"advance"` the cursor is `Len(consumed[r])-1`, while in
`"access"` the just-appended read has not yet advanced the cursor, so it is
`Len(consumed[r])-2`.

For `i` in `0..MaxSeq-1`, say its prefix is published when every sequence in
`0..i` belongs to `publishedSeq`. `Liveness` requires that once a prefix
through `i` is published, every consumer eventually has a history of length at
least `i+1`.

`StateConstraint` bounds only `nextSeq <= MaxSeq`.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

## Observable Interface

Declare exactly the ten observable variables and four actions in
`interface.yaml`. Auxiliary state and helper operators are allowed.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`, defining all
required operators from `interface.yaml`.
