# Multi-producer multicast sequence ring

## Summary

Multiple producers claim global sequence numbers and publish into a bounded
ring, while every consumer reads the same sequence stream in order. Slot
access is split into begin/end actions and wrap rounds are marked by parity.

## Why selected

This concurrent-data-structure task combines nonblocking-style sequencing,
bounded-buffer backpressure, slot reuse, out-of-order producer completion, and
multicast consumers. It is compact enough for exhaustive TLC scopes but has
many realistic implementations that satisfy basic type and race checks while
getting ordering wrong.

## Criteria

**Required behavior.**

The public task description in `task-input/prompt.md` defines
the protocol. The candidate must implement the observable
interface in `task-input/interface.yaml`.

The seven observable variables preserve the state structure
of the pinned model. The ring remains a single record containing
slot values and the reader and writer access sets.

The source adapter maps the public names to the corresponding
source declarations. The four action signatures are unchanged.

`TypeOK`, `Safety`, and `Liveness` correspond to the source
operators `TypeOk`, `NoDataRaces`, and `Liveliness`, respectively.

**Behavior discriminators.**

- Writers claim distinct sequence numbers before publication.
- Writers may finish publishing out of claim order.
- A reader cannot skip an unpublished sequence.
- Slot reuse depends on the slowest completed reader cursor.
- Publication markers alternate across successive wrap rounds.
- A read appends the slot value before advancing the cursor.
- Concurrent readers may share a slot, while a writer must have
  exclusive access to its slot.

The access sets record ongoing operations. The race invariant
checks their consistency independently of the transition guards.

**Scope and assumptions.**

The small configuration matches the behavior comparison. The other
configurations exercise slot reuse at shorter publication bounds.

| Configuration | Writers | Readers | Ring size | Publication bound |
|---|---:|---:|---:|---:|
| Edge | 1 | 1 | 1 | 2 |
| Small | 2 | 2 | 4 | 10 |
| Medium | 2 | 2 | 2 | 3 |

The edge case exercises immediate slot reuse. The small configuration
checks multicast delivery over multiple wrap rounds. The medium
configuration exercises backpressure on a two-slot ring.

The source execution uses both pinned configurations. They use
two writers, four slots, and a publication bound of ten. The
safety configuration has three readers. The temporal configuration
has two readers and also checks `Liveliness`.

The behavior configuration uses the two-reader temporal scope.

**Fairness and liveness.**

The source imposes weak fairness separately on `BeginRead(r)`
and `EndRead(r)` for each reader. Writers have no fairness
assumption and may leave a publication gap indefinitely.

Once a contiguous prefix has been published, a reader can consume
its next event. Backpressure prevents another writer from reusing
the corresponding slot before that reader completes the read.
Weak fairness ensures that the reader begins and completes each
continuously enabled read.

The source temporal property uses a bounded `CHOOSE` expression
to select an available sequence. The public property preserves
that choice rule.

An independent bounded check also tested delivery of every
contiguously published prefix. A prefix through sequence `i`
was considered published when `i < next_sequence` and every
writer still in the access phase held a claim greater than `i`.
The check required every reader eventually to contain the
correct value at position `i + 1` of its consumption history.

The following checks used the two-writer, two-reader scope with
four slots and a publication bound of ten.

| Reader fairness | Prefix delivery | Distinct states |
|---|---|---:|
| Both weak fairness assumptions | Passed | 14,365 |
| Without weak fairness on BeginRead | Temporal counterexample | 14,365 |
| Without weak fairness on EndRead | Temporal counterexample | 14,365 |

Without fairness on beginning a read, a reader may remain ready
indefinitely while published events are available. Without
fairness on completing a read, a reader may remain in the access
phase indefinitely and fail to consume subsequent events.

These bounded checks support the original reader fairness
assumptions for prefix delivery in the tested scope. They do
not establish progress of writers or an unbounded proof.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The task uses `Disruptor_MPMC.tla` and its `RingBuffer.tla`
dependency from the official TLA+ Examples repository at revision
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

The imported specifications and their original TLC configurations
remain unchanged. The source adapter preserves the observable
state structure and maps the public names to source declarations.

The bounded-execution record covers both original source
configurations. The additional fairness experiments were performed
separately using temporary model-checking wrappers.

**References.**

- [Official TLA+ Disruptor module](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor)
