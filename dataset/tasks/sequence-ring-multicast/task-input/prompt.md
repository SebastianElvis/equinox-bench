# Bounded sequence-ring multicast

## Model

Model a shared ring buffer with multiple writers and readers.
Writers claim globally ordered sequence numbers and publish the
claimed numbers as event values. Every reader consumes the same
event stream in sequence order.

`Writers` and `Readers` are finite, nonempty, disjoint sets of
thread identifiers. `Size` and `MaxPublished` are positive integers.
The constant `NULL` is distinct from every integer.

The ring has indices `0..(Size - 1)`. Sequence number `s` occupies
slot `s % Size`. Its wrap round is `s \div Size`.

## State

Use the following seven observable variables.

- `ringbuffer` is a record containing three fields. The field
  `"slots"` maps each index to an integer event value or `NULL`.
  The field `"readers"` maps each index to a subset of `Readers`.
  The field `"writers"` maps each index to a subset of `Writers`.
  The two sets record the threads currently accessing that slot.
- `nextSeq` is a natural number identifying the next sequence
  available for a writer to claim.
- `claimed` maps each writer to its most recently claimed integer
  sequence number.
- `publishedParity` maps each index to a Boolean publication marker.
- `cursor` maps each reader to the integer sequence number of its
  most recently completed read.
- `phase` maps every writer and reader to either `"Advance"` or
  `"Access"`.
- `consumed` maps every reader to a sequence of natural numbers
  recording the event values it has read.

Initially every slot contains `NULL` and every slot access set
is empty. The next sequence number is zero. Every writer claim
and reader cursor is -1. All publication markers are false,
all consumption histories are empty, and all threads are in
the `"Advance"` phase.

## Shared-memory interaction

A writer reserves a sequence number before completing publication.
Writers may finish their publications in a different order from
the order in which they claimed their sequence numbers.

The slowest reader limits how far writers can advance. A writer
can claim sequence number `s` only when the minimum reader cursor
is at least `s - Size`.

For any integer sequence number `s`, its publication test compares
the marker of slot `s % Size` with the Boolean value of
`(s \div Size) % 2 = 0`. The sequence passes this test when
the two Boolean values are equal.

Completing a write flips the marker of its slot. This distinguishes
successive uses of the same slot as the ring wraps.

Readers examine only the sequence immediately following their
completed cursor. A later publication cannot allow a reader to
skip an earlier sequence.

## Transitions

Each transition performs one of the following atomic actions.
Every state component not explicitly updated by an action remains
unchanged.

### Begin a write

`BeginWrite(writer)` requires the writer to be in the `"Advance"`
phase. Let `s` be the current value of `nextSeq` and let `i` be
the corresponding ring index.

The minimum reader cursor must be at least `s - Size`.

The action performs all of the following updates atomically.

- Set the writer's claim to `s`.
- Increment `nextSeq` by one.
- Change the writer's phase to `"Access"`.
- Add the writer to the writer set of slot `i`.
- Store the value `s` in slot `i`.

### Complete a write

`EndWrite(writer)` requires the writer to be in the `"Access"`
phase. Determine the target slot from its current claim.

Remove the writer from that slot's writer set, flip the slot's
publication marker, and return the writer to `"Advance"`.
The writer retains its most recent claim.

### Begin a read

`BeginRead(reader)` requires the reader to be in the `"Advance"`
phase. Let `s` be its completed cursor plus one and let `i` be
the corresponding ring index.

The publication test for `s` must hold.

Change the reader's phase to `"Access"`, add the reader to the
reader set of slot `i`, and append the current value of that slot
to the reader's consumption history.

The completed cursor remains unchanged during this action.

### Complete a read

`EndRead(reader)` requires the reader to be in the `"Access"`
phase. Determine the target slot from its completed cursor plus
one.

Remove the reader from that slot's reader set, increment its
completed cursor by one, and return it to `"Advance"`.

### Next-state relation

`Init` specifies the initial state described above.

`Next` is the disjunction of the four actions, existentially
quantified over their respective writer or reader identifiers.
The actions use exactly the enabling conditions given above.

`Spec` combines initialization, the next-state relation allowing
stuttering over all seven observable variables, and the fairness
conditions below.

## Faults

Threads do not crash or change membership. Events are neither
lost nor corrupted. Threads may be delayed arbitrarily, subject
to the stated fairness assumptions.

## Fairness

For every reader separately, impose weak fairness on
`BeginRead(reader)` and weak fairness on `EndRead(reader)`.

Each continuously enabled reader action must eventually occur.
Writer actions have no fairness requirement.

A writer may therefore leave a claimed sequence unpublished
indefinitely. Readers must respect such publication gaps.

## Properties

`TypeOK` checks the state domains described above, including
the record fields, thread sets, integer claims and cursors,
Boolean publication markers, thread phases, and consumption
histories.

`Safety` requires every slot to satisfy both conditions below.

- Its reader set or its writer set is empty.
- Its writer set contains at most one writer.

For `Liveness`, first determine an available sequence number
in each state using the following rule.

Form a candidate set containing all current writer claims and
one less than the minimum current writer claim.

Use a bounded `CHOOSE` over this set to select a number `k`
satisfying the following implication. If `k` passes the publication
test, then no writer currently claims `k + 1` with `k + 1`
also passing the publication test.

Use the same parity test for every candidate, including negative
candidates. The choice rule does not require a numerical maximum.

For every reader `r` and each integer `i` from zero through
`MaxPublished - 1`, require that eventually the following
implication holds forever.

If `i` lies in the range from zero through the selected available
sequence number in the current state, then the history of `r`
has length at least `i + 1` and its element at position `i + 1`
equals `i`.

The temporal operators apply to the entire implication.

`StateConstraint` is exactly `nextSeq <= MaxPublished`.
Apply this bound as a model-checking state constraint.
The write action itself uses the capacity condition described
in the transitions.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxPublished`, `Writers`, `Readers`, `Size`, `NULL`
- Variables: `ringbuffer`, `nextSeq`, `claimed`, `publishedParity`, `cursor`, `phase`, `consumed`
- Actions: `BeginWrite(writer)`, `EndWrite(writer)`, `BeginRead(reader)`, `EndRead(reader)`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, `StateConstraint`

## Deliverables

Provide an executable `Solution.tla`, its `Solution.cfg`,
and `submission.json`. Define all required constants, variables,
actions, and operators with the signatures listed above.

Use direct TLA+ for the model. Helper operators are permitted
without changing the observable state or transition semantics.
