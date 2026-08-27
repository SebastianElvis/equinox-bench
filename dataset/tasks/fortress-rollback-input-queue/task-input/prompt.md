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

Initially the ring contains blank inputs, indices and length are zero, tracked
frames are null, the last confirmed input is blank, delay is zero, and the
queue is not frozen.

## Shared-memory interaction

Every action is atomic. Calls from input insertion, simulation reads,
rollback, delay control, and peer-removal logic interleave nondeterministically.
Do not model locks or weak memory.

## Transitions

`A1(input)` adds a non-frozen local input. Its delayed frame must be in
range and directly follow the last added frame, unless it is the first input.
It writes at `V5`, advances the ring, updates the last confirmed input, and
advances `V11` if a full buffer is overwritten.

`A2(input)` performs the same update. If no incorrect frame is
recorded and the new value differs from the old prediction basis, it records
the delayed frame as the first incorrect prediction.

`A6(frame)` raises `V9` when needed without changing the
ring. `A3(upToFrame)` removes one oldest entry when it is no
later than the bound and the bound is strictly before the last requested
frame. `A7` clears a recorded incorrect frame after rollback.

`A8(newDelay)` may set any valid delay before the first input. Equal
delay and every change on a frozen queue are no-ops. After input starts, a
one-step increase appends one copy of the latest confirmed value when capacity
and frame range permit. A larger increase on a full queue and every decrease
are no-ops. Repeated one-step actions model larger accepted increases.

`A4` freezes a live queue while keeping its current confirmed value and a
null `V3`. `A5(f)` freezes a live queue at an agreed frame. If
the exact frame is present, it rolls the confirmed value to that record and
records the frame. A null or missing frame freezes without making a frame
claim. `A9(f)` re-rolls an already-frozen queue when the exact
frame is present. A missing or null frame leaves its value and earlier frame
claim unchanged.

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
