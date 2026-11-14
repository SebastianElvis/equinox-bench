# Natural-language formalization task

## Model

Model one player's circular input queue in a rollback-networked game. The
queue stores confirmed inputs, tracks incorrect predictions, protects requested
frames from discard, adjusts frame delay, and freezes a deterministic value
after graceful peer removal.

Use the exact bounded source instance: capacity 3, maximum frame 4, null-frame
sentinel 999, and input values from 0 through 3.

## State

Expose the exact variables `V6`, `V5`, `V11`, `V10`,
`V7`, `V9`, `V1`,
`V8`, `V2`, `V4`, and `V3`.

`V6` maps ring indices to records with `frame` and `value` fields. `V5`
is the next write position, `V11` is the oldest valid position, and `V10`
is the number of valid entries. The three tracked-frame variables record the
last added frame, greatest requested frame, and first wrong prediction.
`V8` is the prediction basis. `V2` shifts added frames.
`V4` stops additions. `V3` records an agreed frame only after a
successful roll to an input still present in the ring.

The blank input is the record with `frame` 999 and `value` 0. The null frame
999 is an ordinary number in every frame comparison, so it is greater than
every real frame.

Initially the ring contains blank inputs, indices and length are zero, tracked
frames are null, the last confirmed input is blank, delay is zero, and the
queue is not frozen.

## Shared-memory interaction

Every action is atomic. Calls from input insertion, simulation reads,
rollback, delay control, and peer-removal logic interleave nondeterministically.
Do not model locks or weak memory.

## Transitions

`A1(input)` adds a local input with fields `frame` and `value`. It is enabled
when the queue is not frozen, the input frame is in `0..4`, and the input
frame plus `V2` is at most 4. The delayed frame, the input frame plus `V2`,
must also be one more than `V7`, unless `V7` is null. `A1` writes the record
with the delayed frame and the input value at index `V5`. It sets `V8` to the
same record and sets `V7` to the delayed frame. It advances `V5` by one
modulo 3. When `V10` is less than 3, it increments `V10`. When `V10` is
already 3, it keeps `V10` and advances `V11` by one modulo 3.

`A2(input)` performs the same update. In addition, if `V1` is null and the
input value differs from the value of the old `V8`, it sets `V1` to the
delayed frame. Otherwise it keeps `V1`.

`A6(frame)` is enabled for every frame in `0..4` and does not change the
ring. It sets `V9` to `frame` only when `frame` is numerically greater than
`V9`. Thus `A6` never raises a null `V9`. `A3(upToFrame)` is enabled when
`upToFrame` is in `0..4`, `upToFrame` is strictly less than `V9`, `V10` is
positive, and the frame of the entry at `V11` is at most `upToFrame`. A null
`V9` therefore never blocks a discard. `A3` advances `V11` by one modulo 3
and decrements `V10`. It does not change the ring contents. `A7` is enabled
when `V1` is not null, and it sets `V1` to null.

`A8(newDelay)` takes a delay in `0..2`. When `newDelay` equals `V2`, `A8` is a
no-op. On a frozen queue, `A8` may always act as a no-op. While `V7` is null,
`A8` may set `V2` to `newDelay`, even on a frozen queue. After input starts, a
one-step increase on a live queue is enabled when `V7` plus 1 is at most 4
and `V10` is less than 3. It writes the record with frame `V7` plus 1 and the
value of `V8` at index `V5`, and it sets `V8` to that record. It advances
`V5`, increments `V10` and `V7`, keeps `V11`, and sets `V2` to `newDelay`.
After input starts, every increase on a live full queue is a no-op, and every
decrease is a no-op. No other case of `A8` is enabled. Repeated one-step
actions model larger accepted increases.

A frame `f` is present when `f` is not null and the ring entry at index
`f % 3` has frame `f`. `A4` freezes a live queue while it keeps its current
`V8` and a null `V3`. `A5(f)` takes any frame, including null. It is enabled
on a live queue and freezes it. If `f` is present, it sets `V8` to the ring
entry at index `f % 3` and sets `V3` to `f`. Otherwise it keeps `V8` and
sets `V3` to null. `A9(f)` takes any frame, including null. It is enabled on a
frozen queue. If `f` is present, it sets `V8` to the ring entry at index
`f % 3` and sets `V3` to `f`. Otherwise it keeps `V8` and `V3`.

`Next` chooses any enabled operation above with bounded arguments.

## Faults

There is no crash transition. The freeze actions represent the queue effects
of graceful peer removal. Missing or evicted freeze frames fail safely without
inventing a value claim.

## Fairness

`Spec` starts in `Init` and permits stuttering through `Next`. The checked
safety model has no fairness condition. `O9` is
defined by the source but is not checked by the supplied config.

## Properties

`O20` combines the type invariant, queue-length and index bounds,
no overflow, FIFO frame ordering, deterministic frozen value, and honest
freeze-frame tracking.

`O1` is the blank input. `O5`, `O11`, `O2`, and `O10` define the
frame set, input-value set, ring-index set, and input-record set. `O13(n)`,
`O17(i)`, and `O14(i)` define modulo, previous-index, and next-index
operations. `O8(f)` tests for an exact non-null frame in its ring slot, and
`O3(f)` returns that slot. `O12` relates a nonempty queue length to its head
and tail. `O19`, `O18`, `O15`, `O16`, `O4`, `O7`, and `O6` state the
length, index, overflow, frame-gap, FIFO, frozen-value, and freeze-frame
properties. `O22` is the type invariant. `O21` is the finite state
constraint.

Frozen-value determinism requires a queue frozen at a present non-null frame
to hold exactly the input record stored for that frame. Freeze-frame honesty
requires a live queue to have no recorded freeze frame and every non-null
recorded frame to be present. The finite checker also uses `O21`
to keep frames, length, and delay in the source bounds.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MAX_FRAME`, `NULL_FRAME`, `QUEUE_LENGTH`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(input)`, `A2(input)`, `A3(upToFrame)`, `A4`, `A5(f)`, `A6(frame)`, `A7`, `A8(newDelay)`, `A9(f)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13(n)`, `O14(i)`, `O15`, `O16`, `O17(i)`, `O18`, `O19`, `O2`, `O20`, `O21`, `O22`, `O3(f)`, `O4`, `O5`, `O6`, `O7`, `O8(f)`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
