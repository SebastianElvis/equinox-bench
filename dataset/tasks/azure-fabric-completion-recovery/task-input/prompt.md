# Natural-language formalization task

## Model

Model a bounded completion registry, a kernel submission-ring counter, reusable
request slots, zero-copy buffer lifetime, and connection teardown/reconnect.
`Ids` is the finite reusable slot set. `MaxInflight` bounds simultaneous live
registry entries and `MaxOps` bounds all issues across slot reuse.

## State

`V2` is one of the strings `"Connecting"`, `"Handshaking"`, `"Established"`,
`"TearingDown"`, or `"Down"`; each value names the connection phase of the
same name. For each id, `V11` is one of the strings `"Unused"`, `"Issued"`,
`"Completed"`, or `"Failed"`, which name the slot status. For each id, `V7`
is one of the strings `"None"`, `"Zc"`, or `"NonZc"`. `"None"` marks a slot
with no operation kind yet, `"Zc"` marks a zero-copy send, and `"NonZc"`
marks an ordinary operation; `V3` counts zero through two completions; `V9` records delivery
of the result; `V1` records buffer ownership; and `V4` is the reuse
generation. `V5` is the registry live counter, `V6` is the total
issue count, `V10` is the kernel submitted counter, and `V8`
contains one record for each zero-copy notification still owed after
failure. Each record in `V8` has exactly the fields `"id"` and `"gen"`.
The `"id"` field holds the failed slot id. The `"gen"` field holds the
generation of that slot at the failure.

Initially the connection is Connecting, all slots are unused at generation
zero, every Boolean is false, and every counter and set is empty.

## Shared-memory interaction

Issuing reserves both registry and ring capacity and pins a buffer. An ordinary
operation needs one completion. A zero-copy send needs a result completion
followed by a notification completion; its buffer remains pinned until the
second. Registry slots may be recycled, but stale notifications retain their
old generation.

## Transitions

- `A2` advances Connecting to Handshaking and then Established.
  `A1` changes Established to TearingDown. `A8` reaches
  Down only when no request is outstanding. `A10` returns Down to
  Connecting without discarding pending late notifications.
- `A9(i, k)` requires an established connection, capacity, issue budget,
  and an unused slot. It marks the slot issued with kind Zc or NonZc, pins its
  buffer, and increments registry, ring, and total issue counters.
- `A4(i)` records the result and sets the reply exactly once but
  leaves the request live and pinned. `A6(i)` completes it,
  unpins the buffer, and decrements both live counters.
- `A3(i)` performs result delivery, completion, unpin, and both
  counter decrements in one step.
- `A7(i)` applies during teardown. It marks an issued request failed,
  unpins it, and decrements the registry counter without setting a reply. A
  zero-copy request failed after its first completion adds an old-generation
  record to `V8` and leaves the ring counter unchanged; every other
  failure decrements the ring counter.
- `A5(lc)` removes one recorded stale notification and decrements only
  `V10`. `A11(i)` resets a completed or failed slot to `"Unused"` with kind
  `"None"`, zero completions, and both Booleans false. It increments the
  slot generation and changes neither live counter.

## Faults

Connection teardown may occur at any established instant and may fail requests
one at a time. A zero-copy notification may arrive after failure, slot recycle,
and reconnect. Generations must prevent delivery to a new occupant.

## Fairness

Require weak fairness, separately for every id, on the three normal completion
delivery actions. Connection lifecycle, issue, failure, recycle, and late-CQE
delivery are not fair.

## Properties

`O3` requires every issued request eventually to complete or
fail. `O15` checks domains. `O1` equates the registry counter
with outstanding ids and enforces capacity. `O10` accounts for
the counter difference using late notifications. `O6`
separates stale and live occupants. `O4`,
`O11`, and `O8` enforce result and buffer
lifetime contracts. `O2`, `O7`, and `O13` are the connection, operation-kind,
and request-status sets listed above. `O9` is the set of ids with status
Issued. `O5` is the stated conjunction of weak-fairness conditions. `O12`
bounds the live counter by the number of ids and bounds the issue and generation
counters by `MaxOps`. `O14` is the union of all permutations of `Ids`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Ids`, `MaxInflight`, `MaxOps`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10`, `A11(i)`, `A2`, `A3(i)`, `A4(i)`, `A5(lc)`, `A6(i)`, `A7(i)`, `A8`, `A9(i, k)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
