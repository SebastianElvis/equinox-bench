# Natural-language formalization task

## Model

Model a fixed-size page buffer pool with FIFO allocation and per-key
single-flight loading. `Tasks` and `Keys` are finite sets, `P` is the physical
page count, and each allocation consumes `StripePages`. `MaxCancels` bounds
leader cancellation. `NONE` denotes no task or key. For this task,
`ReleaseBeforeWake` and `PreserveOnCancel` are both fixed to false; they remain
part of the observable interface but are not free behavior choices.

## State

`st` records each task's stage using these exact string literals: `"init"`
means not started, `"want"` means wanting a slot, `"lead"` means leader
awaiting a page, `"needpg"` means FIFO page waiter, `"io"` means performing
I/O, `"park"` means parked subscriber, `"read"` means reader, and `"done"`
means finished.
`tkey` records its chosen key. Per key, `ss` is Idle, Loading, Ready, or Error;
those slot states are the exact strings `"Idle"`, `"Loading"`, `"Ready"`, and
`"Error"`.
`ldr` is the leader; `slotPage` records an attached stripe; `orphanPage`
records a detached but unreleased stripe; `parked` is the subscriber set;
`holds` counts active readers; and `teePending` records an unfinished
write-back. `freeCount` is the number of free pages, `waitQ` is the ordered
allocator wait queue, and `cancels` counts leader cancellations.

Initially all tasks are unstarted, all slots idle, all pages free, and every
queue, hold, and pending indicator is empty.

## Shared-memory interaction

The first task to claim an idle key becomes its only loader. Contending tasks
park on the slot. A leader obtains one stripe immediately only when enough
pages are free and no FIFO waiter precedes it; otherwise it queues. Readers
hold a terminal slot against recycling while copying.

## Transitions

Expose the following action boundaries and behavior:

- `Start(t)` chooses a key. `BecomeLeader(t)` atomically claims an idle slot.
- `LeaderAcquire(t)` reuses a preserved stripe, takes a free stripe if the
  FIFO is empty, or appends the task to `waitQ`. `NeedPgGrab(t)` serves only
  the queue head when a full stripe is available.
- `ParkSub(t)` parks a contender on a loading slot.
- `ReadStart(t)` removes a task from the parked set and increments the key's
  hold count. `ReadDone(t)` drops that hold and completes. `ReadError(t)`
  completes without a hold.
- `LeaderOk(t)` makes the slot Ready, completes the leader, wakes all parked
  tasks, and starts a tee write. `LeaderFault(t)` similarly makes it Error
  but starts no tee.
- `LeaderCancel(t)` resets Loading to Idle, completes the leader, wakes
  subscribers, and increments `cancels`. With both fixed cleanup constants
  false, it detaches an acquired stripe into `orphanPage` without returning
  pages to `freeCount`.
- `RecycleSlot(k)` returns a terminal attached stripe only after all leaders,
  subscribers, holds, and tee writes are gone. `TeeWrite(k)` clears the tee
  guard. `RecycleIdle(k)` returns an unused preserved stripe.
  `DrainOrphan(k)` returns an orphan only when its slot is terminal.
- `Done` is a stuttering action enabled when every task is done.

The false/false task must retain the source-defined distinguishing behavior:
after a page-holding leader with a parked subscriber is cancelled, the
subscriber may wake, claim leadership, and return the slot to Loading. When
the detached stripe exhausted the pool, that successor joins the FIFO page
queue while `DrainOrphan(k)` is disabled because the slot is not terminal.
The orphan is then stranded and the successor remains blocked.

## Faults

I/O may fail. A loading leader may be cancelled up to `MaxCancels`. There are
no process crashes or page-data errors. Cancellation is recoverable at the
single-flight control layer because a subscriber may take over, but the fixed
wake-before-release cleanup ordering deliberately permits the page-allocation
wedge described above. Do not repair or exclude that behavior.

## Fairness

Use weak fairness per task for start, leader acquisition, FIFO service, reads,
and successful leader completion; and per key for tee completion and both
normal recycling actions. Fault, cancellation, orphan drain, parking, and
terminal stuttering are not fair. Fairness does not enable an action whose
guard is false, so it does not release the orphan from a Loading slot.

## Properties

`SingleFlight` limits each key to one leader. `LeaderConsistency` ties slot
state to leader state. `PageConservation` accounts for every stripe.
`WaitQConsistent`, `HoldsConsistent`, and `TeeSafety` check the corresponding
bookkeeping. These safety properties must hold for the false/false
configuration.

`WaiterLiveness` says a task waiting for a stripe eventually stops waiting.
It must express that obligation, but it is intentionally not satisfied by
this task: the source-defined cancellation behavior above is the required
counterexample. A model that makes `WaiterLiveness` true by returning the
orphan early, preserving the stripe, releasing before waking, disabling
takeover, or omitting the wedged behavior is not faithful.

## Observable Interface

Expose exactly:

- Constants: `Tasks`, `Keys`, `P`, `StripePages`, `MaxCancels`,
  `ReleaseBeforeWake`, `PreserveOnCancel`, `NONE`
- Variables: `st`, `tkey`, `ss`, `ldr`, `slotPage`, `orphanPage`, `parked`,
  `freeCount`, `waitQ`, `holds`, `teePending`, `cancels`
- Actions: `Start(t)`, `BecomeLeader(t)`, `LeaderAcquire(t)`,
  `NeedPgGrab(t)`, `ParkSub(t)`, `ReadStart(t)`, `ReadDone(t)`,
  `ReadError(t)`, `LeaderOk(t)`, `LeaderFault(t)`, `LeaderCancel(t)`,
  `RecycleSlot(k)`, `TeeWrite(k)`, `RecycleIdle(k)`, `DrainOrphan(k)`, `Done`
- Operators: `Init`, `Next`, `Fairness`, `Spec`, `WaiterLiveness`,
  `SingleFlight`, `LeaderConsistency`, `PageConservation`,
  `WaitQConsistent`, `HoldsConsistent`, `TeeSafety`, `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Supply a
finite configuration that fixes `ReleaseBeforeWake` and `PreserveOnCancel` to
false and exercises the required wedge. Safety checking and the expected
`WaiterLiveness` counterexample must be runnable separately.

## Source record
This prompt selects an alternate cleanup configuration explicitly defined by
the pinned Azure
[buffer-pool single-flight model](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.tla),
whose committed [TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.cfg)
uses the non-wedging true/true reference setting. The surrounding behavior is
documented in the pinned
[unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md).
