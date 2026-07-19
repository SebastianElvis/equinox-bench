# Scored task 001

## Model

Model a fixed nonempty finite set `Proc` of shared-memory threads and a finite
set `Obj` of bounded object identities. `None` is distinct from both sets.
`MaxEra`, `MaxFast`, `MaxOps`, and `MaxTag` are positive finite bounds, with
`MaxTag` at least `MaxOps`. Execution is sequentially consistent. Wide
compare-and-swap and fetch-and-add steps are represented atomically.

Era zero means “no reservation.” Real allocation and retirement eras are in
`1..MaxEra`. Object identities are not reused after reclamation.

## State

Expose every variable and exact type declared in the task interface. The main
state groups are:

- object lifecycle: `life`, `birthEra`, `retireEra`, and retire-list `owner`;
- each thread's current-operation reservation pair: `reservationEra` and
  `reservationTag`, plus its protected set `held` and the distinct completed
  slot era `protectedEra[thread][obj]` for every held object;
- bounded protection-operation state: `phase`, `requested`, `parentObj`,
  `observedEra`, `attempts`, and `completed`;
- tagged slow requests and results: `requestTag`, `requestParentEra`,
  `resultReady`, `resultObj`, `resultEra`, `startCount`, and `endCount`;
- helper state and the two special reservations: `helping`, `helperTag`,
  `helperObservedEra`, `parentGuard`, and `handoffGuard`; and
- ordered cleanup state: `scanPhase`, `scanObj`, `scanEnd`, `scanStart`, and
  `firstClear`.

Initially all objects are free with zero eras and no owner. The global era is
one. All reservations, tags, counters, attempts, results, helper state, scan
state, and completed-operation counts are empty or zero; all thread phases are
idle.

## Object lifecycle

`Allocate(thread, obj)` requires an idle thread and a free object. It makes the
object live, records the current era as its birth era, and leaves its retirement
era zero.

`Retire(thread, obj)` requires a live object. It changes the object to retired,
records the current era, and places it in the caller's retire list by setting
its owner. Retirement is legal while another thread still protects the object.

## Bounded protection

`BeginProtect(thread, obj, parent)` begins only when the thread is idle or
already protected, has remaining operation budget, and `obj` is live.
`parent` is either `None` or an object already in that thread's `held` set.
Starting another protection while protected preserves previously held objects.
The action uses a fresh current-operation slot: it records the request, resets
the failed-attempt count, resets `reservationEra` and `observedEra` to zero,
and enters the fast phase without changing any `protectedEra` entry.

`FastSucceed(thread)` requires a fast-phase request whose observed era equals
the global era. It publishes that era as the normal reservation, returns and
adds the requested object only if it is still live (otherwise it returns
`None`), records that era in the returned object's distinct `protectedEra`
slot, increments `completed`, and enters the protected phase.

`FastRetry(thread)` requires a fast-phase request whose observed era differs
from the global era. It publishes and records the new global era and consumes
one fast attempt. Before `MaxFast` failures it stays in the fast phase; on the
`MaxFast`th failure it enters the publish phase.

## Tagged slow path

`PublishRequest(thread)` requires the publish phase. It increments
`startCount`, captures the current normal reservation tag in `requestTag`,
captures the parent object's birth era in `requestParentEra` (zero for
`None`), marks the result unavailable, and enters the pending phase. The
request tag must still be below `MaxTag`.

While pending and not completed, `SlowRetry(thread)` may refresh
`observedEra` and the normal reservation after a global-era change.
`SelfComplete(thread)` may instead complete after an unchanged era. It
increments the reservation tag, adds the requested object only if it remains
live, increments `endCount` and `completed`, and enters the protected phase.
For a live returned object it also records the stable era in that object's
distinct `protectedEra` slot.

## Helping and era advance

`BeginHelp(helper, target)` selects a distinct pending target with no result
and an idle helper slot. It records the target and its current request tag,
publishes the target's `requestParentEra` in `parentGuard`, samples the global
era, and publishes that sample in `handoffGuard`.

`RetryHelp(helper)` requires an active help whose sampled era changed. It
refreshes both the sample and `handoffGuard`.

`CompleteHelp(helper)` requires an unchanged sampled era, a still-pending
target, and a captured `helperTag` matching the unchanged current request tag.
It publishes the requested object if that object remains live, otherwise
`None`; pairs the result with the sampled era; marks the result ready; and
atomically advances the target's normal reservation era and tag. The target
enters the ready phase.

`EndHelp(helper)` is enabled after the captured request is no longer pending
or the target has moved to a different request tag. It clears the helper
identity, captured tag, and both special reservations.

`ConsumeResult(thread)` requires the ready phase. It installs the published
result era and advanced tag, adds a non-`None` result to `held`, increments
and records its distinct completed-slot era in `protectedEra`, increments
`endCount` and `completed`, and enters the protected phase.

`AdvanceEra(thread)` may increment `globalEra` only below `MaxEra` and only
when no published request remains in the pending phase. A ready but not yet
consumed result does not block the increment. The thread parameter identifies
the advancing thread but does not otherwise change its local state.

`Clear(thread)` requires the protected phase. It clears the current
reservation, every completed per-object slot era, and the held set, then
returns the thread to idle.

## Ordered cleanup

A reservation era conflicts with a retired object exactly when it is nonzero
and lies in that object's inclusive birth-to-retirement interval.

`BeginScan(thread, obj)` requires an idle scan slot and a retired object owned
by the thread. It records `endCount` in `scanEnd`, selects the object, and
enters the normal-scan phase.

`FirstScan(thread)` records in `firstClear` whether every current-operation
reservation, every completed per-object `protectedEra`, and every
`parentGuard` is nonconflicting, then enters the start-snapshot phase.

`ReadScanStart(thread)` records `startCount` after the first scan and enters
the second-scan phase.

`FinishScan(thread)` always terminates the scan. It reclaims the selected
object exactly when `firstClear` holds and either the end/start snapshots are
equal, or every `handoffGuard`, current-operation reservation, and completed
per-object `protectedEra` is nonconflicting at this second check. It then
clears all scan-local state.

## Safety and progress

`Safety` must imply at least:

- no reclaimed object is held by any thread;
- every held object is live or retired, and its distinct completed-slot
  `protectedEra[thread][obj]` conflicts with its lifespan;
- lifecycle eras and retire-list ownership are coherent;
- `endCount` never exceeds `startCount`;
- ready results and active helper reservations are coherent with their phases
  and tags; and
- no protection completion may return or hold an object after it was
  reclaimed. A stale era value may be published after a cleanup scan, but
  revalidation must then return `None` rather than the reclaimed identity.

Use weak fairness only for continuations of already-started protection,
helping, and cleanup work. Do not require fairness for allocation, beginning a
new protection, era advance, retirement, or beginning cleanup.

`Liveness` requires every begun protection operation eventually to reach the
protected phase, every active helper eventually to clear its special
reservations, and every begun cleanup scan eventually to return to its idle
scan phase.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. The module name
must be `Solution`. Define every required observable action with its exact
signature and define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`,
and `StateConstraint`. `Spec` permits stuttering and includes exactly the
progress fairness described above. Auxiliary helpers and state are permitted,
but required observable names and types may not change.
