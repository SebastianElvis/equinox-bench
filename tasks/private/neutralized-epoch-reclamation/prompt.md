# Bounded neutralized epoch reclamation

## Model

Model a finite memory-reclamation subsystem used by a lock-free data
structure. `Thread` and `Record` are nonempty finite sets. `MaxEpoch` and
`MaxIncarnation` are positive natural-number bounds. `None` is distinct from
every thread, every record, and every natural epoch value in
`0..MaxEpoch`.

The epoch is deliberately a bounded, monotone abstraction: it starts at zero,
can increase only while it is strictly below `MaxEpoch`, and never wraps.
This avoids treating a wrapped epoch number as a fresh announcement. Records
retired too near the bound can remain unreclaimed in a finite run.

The exact phase strings are `quiescent`, `active`, `neutralized`,
`recovering`, and `crashed`.

The observable interface in `task.yaml` names the closed aliases `Phase`,
`Epoch`, `Incarnation`, `MaybeEpoch`, and `MaybeThread`. These are exact
types: do not add phase values, use modular epochs or incarnations, represent
`None` as a quoted string, or admit any other sentinel.

## State

Initially every thread is quiescent in incarnation zero. Both fields of its
paired announcement are zero, no signal is pending, and it holds no record.
The global epoch is zero. Every record is live; every per-thread, per-epoch
bag is empty; no record has a retirement stamp or owner; and no record is
reclaimed.

`bags[t][e]` is thread `t`'s private bag for records unlinked exactly in epoch
`e`. Once set, a record's `retiredAt` and `retireOwner` fields never change.
At all times every record is in exactly one of these lifecycle classes:
live, in exactly one retirement bag, or reclaimed. Reclamation removes a
record from its unique bag but preserves its retirement stamp and owner.

## Thread operations

`BeginOperation(t)` is enabled only for a quiescent thread. It enters
`active`, clears its held set, and atomically announces the current
`globalEpoch` paired with its current `incarnation`.

`AcquireRecord(t,r)` is enabled only when `t` is active and `r` is live. It
adds `r` to `held[t]`. Repeating the acquisition is harmless.

`RetireRecord(t,r)` is enabled only when `t` is active and `r` is live. It
unlinks `r`, removes it from `live`, inserts it into `bags[t][globalEpoch]`,
and permanently records that epoch and owner. Other active threads may
already hold `r`; retirement itself does not invalidate their pointers.

`EndOperation(t)` is enabled only for an active thread. It becomes
quiescent, discards every held pointer, clears any pending signal and its
source, and refreshes the paired epoch/incarnation announcement.

## Neutralization, crash, and recovery

A paired announcement is fresh exactly when both its epoch equals the current
global epoch and its incarnation equals the thread's current incarnation.
Matching only one field is not sufficient.

`RequestNeutralization(requester,target)` requires distinct threads. The
requester must be active, the target must be active, no signal may already be
pending for the target, and the target's paired announcement must be stale.
The target's incarnation must also be strictly below `MaxIncarnation`, so a
delivered signal can always start one fresh recovery incarnation rather than
leaving a terminal neutralized thread at the bound.
It sets `pendingSignal[target]` and records `requester` in
`signalFrom[target]`; it does not itself clear pointers.

`DeliverNeutralization(target)` is enabled only for an active target with a
pending signal. Delivery changes the target to `neutralized`, discards all of
its held pointers, and clears the pending flag. `signalFrom[target]` remains
as the delivered-signal provenance until recovery completes.

`Crash(t)` is enabled for an active or recovering thread. It enters
`crashed`, discards all held pointers, and clears any pending signal while
retaining its old paired announcement and signal source. A crashed thread is
crash-stopped: it performs no operation or reclamation steps until recovery.

`BeginRecovery(t)` is enabled for a neutralized or crashed thread only when
its incarnation is below `MaxIncarnation`. It increments `incarnation[t]`,
enters `recovering`, and leaves both announcement fields unchanged. Thus the
old announcement is observably stale during recovery.

`CompleteRecovery(t)` is enabled only in `recovering`. It enters
`quiescent`, clears held pointers, publishes the current epoch paired with
the new incarnation, and clears signal provenance. No incarnation wraps;
once the bound is reached, another recovery cannot begin.

## Epoch advance

`AdvanceEpoch(t)` requires `t` to be active and `globalEpoch < MaxEpoch`.
Every thread must be ready:

- a quiescent, neutralized, or crashed thread is ready without regard to its
  announcement; or
- an active thread is ready only when its paired announcement is fresh.

A recovering thread is never ready. The action increments `globalEpoch` by
one and changes nothing else. Consequently active announcements that were
fresh immediately become stale and block the next advance unless their
threads end, restart, or are neutralized.

## Reclamation

`ReclaimRecord(t,r)` is enabled only when `t` is quiescent or active, `r` is
still in one of `t`'s bags, `globalEpoch` is at least two greater than
`retiredAt[r]`, and no thread holds `r`. It removes `r` from that bag and
adds it to `reclaimed`. It does not reset the retirement stamp or owner and
does not reuse storage. A permanently crashed owner may therefore retain its
own bounded private bags; it does not stop other owners from reclaiming.

The two-advance condition is numeric, not modular. A record retired at epoch
`e` is ineligible at epochs `e` and `e+1`, and first becomes eligible at
epoch `e+2`.

## Fairness and properties

`Spec` uses weak fairness for each thread's end-operation action, signal
delivery, recovery start from `neutralized`, recovery completion, and
reclamation actions. Recovery start from `crashed` is deliberately not fair:
a crash-stopped thread need not recover. It also need not force an operation
to begin or force the epoch to advance.

`TypeOK` checks all declared finite types. `Safety` includes `TypeOK`, the
record lifecycle partition and unique-bag ownership, stable retirement
metadata, absence of held reclaimed records, empty held sets outside
`active`, incarnation consistency for quiescent announcements, and the
epoch/incarnation bounds. A quiescent thread's epoch announcement can become
older when another active thread advances the global epoch; quiescence, not
epoch equality, makes that thread ready.

`Liveness` says:

- any thread that remains in `active`, `neutralized`, or `recovering`
  eventually reaches `quiescent` or `crashed`; and
- any record that remains continuously eligible for reclamation is
  eventually reclaimed.

## Observable interface

Declare exactly the observable variables and parameterized actions listed in
`task.yaml`. You may add auxiliary state, but all required actions must be
reachable in an appropriate finite configuration and their observable
effects must match this description.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. Direct TLA+
and PlusCal are both accepted; PlusCal is translated before scoring.
