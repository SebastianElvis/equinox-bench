# Model

Model `QueueCount` strict component queues, numbered by the exact alias
`Queue == 0..(QueueCount - 1)`, and the bounded identities
`Item == 1..MaxItem`. `QueueCount` is at least two and `MaxItem` is positive.
Each item may be enqueued at most once.

The public abstraction is the operation-based two-choice relaxed FIFO queue.
Sampling is nondeterministic: each operation receives two sampled component
identities `a` and `b`, with replacement. A separate parameter `q` exposes the
selected component and makes ties observable.

# State

Record each component's FIFO sequence, exact successful enqueue and nonempty
dequeue counts, and every item's lifecycle (`"fresh"`, `"queued"`, or
`"removed"`). Give each successful enqueue a unique increasing global stamp.
Record the successful dequeue order and, for each removed item, its rank at
removal: the number of still-queued items with a smaller enqueue stamp.

Empty detection has three modes: `"ready"`, `"collect"`, and `"validate"`.
Record the component cursor, the enqueue-version snapshot (the exact enqueue
count in this abstraction), and the number of completed empty returns.

This finite variant uses a deterministic fallback scan. Every collect and
validation pass starts at component zero and visits components in increasing
numeric order. No other scan start or wraparound order is part of this task.

# Communication

There are no messages. Component queues are linearizable strict FIFO objects.
An enqueue may interleave with either pass of empty detection. Only one
top-level dequeue is represented at a time; this preserves the race relevant
to the versioned double-collect rule without reproducing implementation-level
sub-queue code.

# Transitions

`Enqueue(a, b, q, item)` requires ready or in-progress empty detection to be
in any mode, a fresh item, and valid sampled components. The chosen `q` must
equal `a` or `b` and have minimum `enqCount` among those two samples. Append the
item to component `q`, increment only its enqueue count, assign the next global
stamp, and mark the item queued. Enqueues do not cancel an in-progress empty
check directly; its validation pass detects the changed version.

`StartDequeue(a, b, q)` is enabled only in `"ready"` mode. The chosen `q` must
equal `a` or `b` and have minimum `deqCount` among the samples. If `q` is
nonempty, remove exactly its FIFO head, increment only its dequeue count,
append that item to the global dequeue order, mark it removed, and record its
exact rank at that instant. If `q` is empty, change to `"collect"` mode at
component zero without returning empty. Component zero is the required start
of the deterministic finite-variant scan, independently of which sampled
component missed.

`CollectStep(q)` requires `"collect"` mode and `q` equal to the cursor. First
capture that component's current enqueue version. If it is nonempty, remove
exactly its FIFO head with the same bookkeeping and rank accounting as a
successful `StartDequeue`, then return to `"ready"`. If it is empty, advance
to the next component; after observing the last component empty, begin the
`"validate"` pass at component zero.

`ValidateStep(q)` requires `"validate"` mode and `q` equal to the cursor. If
the current enqueue version differs from the captured one, restart the
`"collect"` pass at component zero without returning empty. If it is unchanged,
advance to the next component. Only validation of the last unchanged
component returns to `"ready"` and increments `emptyReturns`.

# Faults

There are no failures, allocation reuse, counter wraparound, or weak-memory
effects in this task.

# Fairness

No fairness is imposed. Sampling is modeled as nondeterministic choice rather
than probability, so high-probability performance and relaxation bounds are
deliberately outside this finite safety task. `Liveness` is the boolean
constant `TRUE`.

# Properties

`TypeOK` checks all declared domains and the constant assumptions. `Safety`
includes `TypeOK` and requires:

- each queued item occurs in exactly one component and each component remains
  FIFO by increasing enqueue stamp;
- enqueue and dequeue counts agree with component contents;
- fresh, queued, and removed lifecycles agree with stamps and histories;
- every recorded removal rank is exact; and
- an empty return can complete only through a stable collect/validate pair.

The queue is intentionally not strict FIFO. A dequeue may legally return a
newer item from one component while an older item remains in another.
Legality is determined by the two operation-count choices, strict FIFO within
each component, exact rank accounting, and stable empty detection—not by
requiring rank zero.

Candidate-authored `Safety` is diagnostic. Independent hidden properties and
trace witnesses are authoritative.

# Observable Interface

Expose exactly these variables:

- `queues`: `[Queue -> Seq(Item)]`
- `enqCount`, `deqCount`: `[Queue -> 0..MaxItem]`
- `itemState`: `[Item -> {"fresh", "queued", "removed"}]`
- `stamp`: `[Item -> 0..MaxItem]`
- `nextStamp`: `1..(MaxItem + 1)`
- `dequeueOrder`: a sequence of distinct items
- `rankAtRemoval`: `[Item -> 0..MaxItem]`
- `mode`: one of `"ready"`, `"collect"`, or `"validate"`
- `cursor`: `Queue`
- `versionSnapshot`: `[Queue -> 0..MaxItem]`
- `emptyReturns`: `0..MaxItem`

Expose exactly these action signatures: `Enqueue(a, b, q, item)`,
`StartDequeue(a, b, q)`, `CollectStep(q)`, and `ValidateStep(q)`.

You may add helper operators and auxiliary variables, but must not rename or
omit observable variables or actions.

# Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Define `Init`,
`Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, `StateConstraint`, and
`Symmetry`. Numeric queue and item identities are semantically visible, so use
the identity-only symmetry set.
