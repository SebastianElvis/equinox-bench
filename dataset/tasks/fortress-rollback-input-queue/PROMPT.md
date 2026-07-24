# Natural-language formalization task

## Model

Model one player's circular input queue in a rollback-networked game. The
queue stores confirmed inputs, tracks incorrect predictions, protects requested
frames from discard, adjusts frame delay, and freezes a deterministic value
after graceful peer removal.

Use the exact bounded source instance: capacity 3, maximum frame 4, null-frame
sentinel 999, and input values from 0 through 3.

## State

Expose the exact source variables `inputs`, `head`, `tail`, `length`,
`lastAddedFrame`, `lastRequestedFrame`, `firstIncorrectFrame`,
`lastConfirmedInput`, `frameDelay`, `frozen`, and `freezeFrame`, plus `vars`.

`inputs` maps ring indices to records with `frame` and `value` fields. `head`
is the next write position, `tail` is the oldest valid position, and `length`
is the number of valid entries. The three tracked-frame variables record the
last added frame, greatest requested frame, and first wrong prediction.
`lastConfirmedInput` is the prediction basis. `frameDelay` shifts added frames.
`frozen` stops additions. `freezeFrame` records an agreed frame only after a
successful roll to an input still present in the ring.

Initially the ring contains blank inputs, indices and length are zero, tracked
frames are null, the last confirmed input is blank, delay is zero, and the
queue is not frozen.

## Shared-memory interaction

Every action is atomic. Calls from input insertion, simulation reads,
rollback, delay control, and peer-removal logic interleave nondeterministically.
Do not model locks or weak memory.

## Transitions

`AddInput(input)` adds a non-frozen local input. Its delayed frame must be in
range and directly follow the last added frame, unless it is the first input.
It writes at `head`, advances the ring, updates the last confirmed input, and
advances `tail` if a full buffer is overwritten.

`AddRemoteInput(input)` performs the same update. If no incorrect frame is
recorded and the new value differs from the old prediction basis, it records
the delayed frame as the first incorrect prediction.

`GetInput(frame)` raises `lastRequestedFrame` when needed without changing the
ring. `DiscardConfirmed(upToFrame)` removes one oldest entry when it is no
later than the bound and the bound is strictly before the last requested
frame. `ResetPrediction` clears a recorded incorrect frame after rollback.

`SetFrameDelay(newDelay)` may set any valid delay before the first input. Equal
delay and every change on a frozen queue are no-ops. After input starts, a
one-step increase appends one copy of the latest confirmed value when capacity
and frame range permit. A larger increase on a full queue and every decrease
are no-ops. Repeated one-step actions model larger accepted increases.

`Freeze` freezes a live queue while keeping its current confirmed value and a
null `freezeFrame`. `FreezeAt(f)` freezes a live queue at an agreed frame. If
the exact frame is present, it rolls the confirmed value to that record and
records the frame. A null or missing frame freezes without making a frame
claim. `SetFrozenValueAt(f)` re-rolls an already-frozen queue when the exact
frame is present. A missing or null frame leaves its value and earlier frame
claim unchanged.

`Next` chooses any enabled operation above with bounded arguments.

## Faults

There is no crash transition. The freeze actions represent the queue effects
of graceful peer removal. Missing or evicted freeze frames fail safely without
inventing a value claim.

## Fairness

`Spec` starts in `Init` and permits stuttering through `Next`. The checked
safety model has no fairness condition. `IncorrectEventuallyCleared` is
defined by the source but is not checked by the supplied config.

## Properties

`SafetyInvariant` combines the type invariant, queue-length and index bounds,
no overflow, FIFO frame ordering, deterministic frozen value, and honest
freeze-frame tracking.

Frozen-value determinism requires a queue frozen at a present non-null frame
to hold exactly the input record stored for that frame. Freeze-frame honesty
requires a live queue to have no recorded freeze frame and every non-null
recorded frame to be present. The finite checker also uses `StateConstraint`
to keep frames, length, and delay in the upstream bounds.

## Observable Interface

Expose exactly these source names:

- Constants: `QUEUE_LENGTH`, `MAX_FRAME`, `NULL_FRAME`
- Variables: `inputs`, `head`, `tail`, `length`, `lastAddedFrame`,
  `lastRequestedFrame`, `firstIncorrectFrame`, `lastConfirmedInput`,
  `frameDelay`, `frozen`, `freezeFrame`, `vars`
- Types and helpers: `Frame`, `InputValue`, `BufferIndex`, `Input`,
  `BlankInput`, `Mod(n)`, `PrevIndex(i)`, `NextIndex(i)`,
  `HasConfirmedInputAt(f)`, `ConfirmedInputAt(f)`
- Predicates: `TypeInvariant`, `Init`, `StateConstraint`,
  `QueueLengthBounded`, `QueueIndexValid`, `LengthConsistent`, `NoFrameGaps`,
  `FIFOOrdering`
- Actions: `AddInput(input)`, `GetInput(frame)`, `AddRemoteInput(input)`,
  `DiscardConfirmed(upToFrame)`, `ResetPrediction`,
  `SetFrameDelay(newDelay)`, `Freeze`, `FreezeAt(f)`,
  `SetFrozenValueAt(f)`, `Next`
- Properties: `Spec`, `NoBufferOverflow`, `FrozenValueDeterminism`,
  `FreezeFrameHonest`, `SafetyInvariant`, `IncorrectEventuallyCleared`

Do not rename or omit a listed variable, action, or operator. You may add
helpers and auxiliary variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact finite config, constraint, and safety invariant above.

## Source record
This prompt paraphrases the pinned
[model](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/InputQueue.tla),
[config](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/InputQueue.cfg),
[model docs](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/README.md),
and [architecture](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/docs/architecture.md).
