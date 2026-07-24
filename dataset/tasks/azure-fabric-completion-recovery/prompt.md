# Natural-language formalization task

## Model

Model a bounded completion registry, an io_uring submitted counter, reusable
request slots, zero-copy buffer lifetime, and connection teardown/reconnect.
`Ids` is the finite reusable slot set. `MaxInflight` bounds simultaneous live
registry entries and `MaxOps` bounds all issues across slot reuse.

## State

`conn` is Connecting, Handshaking, Established, TearingDown, or Down. For each
id, `status` is Unused, Issued, Completed, or Failed; `kind` is None, Zc, or
NonZc; `cqe` counts zero through two completions; `replySet` records delivery
of the result; `bufPinned` records buffer ownership; and `gen` is the reuse
generation. `inflight` is the registry live counter, `issued` is the total
issue count, `ringInflight` is the kernel submitted counter, and `lateCqes`
contains id/generation records for zero-copy notifications still owed after
failure.

Initially the connection is Connecting, all slots are unused at generation
zero, every Boolean is false, and every counter and set is empty.

## Shared-memory interaction

Issuing reserves both registry and ring capacity and pins a buffer. An ordinary
operation needs one completion. A zero-copy send needs a result completion
followed by a notification completion; its buffer remains pinned until the
second. Registry slots may be recycled, but stale notifications retain their
old generation.

## Transitions

- `Bringup` advances Connecting to Handshaking and then Established.
  `BeginTeardown` changes Established to TearingDown. `FinishTeardown` reaches
  Down only when no request is outstanding. `Reconnect` returns Down to
  Connecting without discarding pending late notifications.
- `Issue(i, k)` requires an established connection, capacity, issue budget,
  and an unused slot. It marks the slot issued with kind Zc or NonZc, pins its
  buffer, and increments registry, ring, and total issue counters.
- `DeliverFirstCqeZc(i)` records the result and sets the reply exactly once but
  leaves the request live and pinned. `DeliverSecondCqeZc(i)` completes it,
  unpins the buffer, and decrements both live counters.
- `DeliverCqeNonZc(i)` performs result delivery, completion, unpin, and both
  counter decrements in one step.
- `FailRequest(i)` applies during teardown. It marks an issued request failed,
  unpins it, and decrements the registry counter without setting a reply. A
  zero-copy request failed after its first completion adds an old-generation
  record to `lateCqes` and leaves the ring counter unchanged; every other
  failure decrements the ring counter.
- `DeliverLate(lc)` removes one recorded stale notification and decrements only
  `ringInflight`. `Recycle(i)` resets a completed or failed slot to Unused and
  increments its generation without changing either live counter.

## Faults

Connection teardown may occur at any established instant and may fail requests
one at a time. A zero-copy notification may arrive after failure, slot recycle,
and reconnect. Generations must prevent delivery to a new occupant.

## Fairness

Require weak fairness, separately for every id, on the three normal completion
delivery actions. Connection lifecycle, issue, failure, recycle, and late-CQE
delivery are not fair.

## Properties

`EventualCompletion` requires every issued request eventually to complete or
fail. `TypeOK` checks domains. `BoundedInflight` equates the registry counter
with outstanding ids and enforces capacity. `RingCorrelation` accounts for
the counter difference using late notifications. `GenerationDetectable`
separates stale and live occupants. `ExactlyOnceCompletion`,
`SendZcBufferSafety`, and `NoCompletionOnDown` enforce result and buffer
lifetime contracts.

## Observable Interface

Expose exactly:

- Constants: `Ids`, `MaxInflight`, `MaxOps`
- Variables: `conn`, `status`, `kind`, `cqe`, `replySet`, `bufPinned`,
  `inflight`, `gen`, `issued`, `ringInflight`, `lateCqes`
- Actions: `Bringup`, `BeginTeardown`, `FinishTeardown`, `Reconnect`,
  `Issue(i, k)`, `DeliverFirstCqeZc(i)`, `DeliverSecondCqeZc(i)`,
  `DeliverCqeNonZc(i)`, `FailRequest(i)`, `DeliverLate(lc)`, `Recycle(i)`
- Operators: `Init`, `Next`, `Fairness`, `Spec`, `EventualCompletion`,
  `TypeOK`, `BoundedInflight`, `RingCorrelation`, `GenerationDetectable`,
  `ExactlyOnceCompletion`, `SendZcBufferSafety`, `NoCompletionOnDown`,
  `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned Azure
[fabric completion model](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/fabric-completion/FabricCompletion.tla)
and its [storage model documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md).
