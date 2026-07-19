# Reusable two-turnstile rendezvous

## Model

`Thread` is a finite nonempty set. `None` is distinct from every thread.
`MaxRound` is a positive integer. Let `N` be the number of threads. Every
thread may execute at most `MaxRound` barrier generations.

The observable interface in `task.yaml` defines the closed aliases `Phase`,
`MaybeThread`, `ParticipantCount`, and `Round`. These are exact: do not add
control phases, treat `None` as a quoted string, or admit counter values
outside the stated finite ranges.

The implementation has one shared accounting lock and two counting
turnstiles. Splitting arrival and departure across explicit actions is part of
the required behavior.

## State

`phase[thread]` is one of `"outside"`, `"arrivalCS"`,
`"arrivalCounted"`, `"arrivalOpen"`, `"entryWait"`, `"inside"`,
`"departureCS"`, `"departureCounted"`, `"departureOpen"`, or
`"exitWait"`.

`lockOwner` is a thread or `None`. `count` is the number of threads currently
counted into the active generation. `entryPermits` and `exitPermits` are the
remaining permits at the two turnstiles. `arrivals[thread]` counts generations
that the thread has entered; `completed[thread]` counts generations it has
fully left.

Initially every thread is outside, the lock is free, the count and both
turnstiles are zero, and both per-thread counters are zero.

## Transitions

`AcquireArrival(thread)` requires a real thread that is outside, has completed
fewer than `MaxRound` generations, and sees a free lock. It acquires the lock
and enters `"arrivalCS"`.

`RecordArrival(thread)` requires that thread to own the lock in `"arrivalCS"`.
It increments both `count` and that thread's arrival counter, then moves to
`"arrivalCounted"`.

`OpenEntry(thread)` requires the lock owner in `"arrivalCounted"`, `count = N`,
and both turnstiles closed. It creates exactly `N` entry permits and moves the
owner to `"arrivalOpen"`.

`ReleaseArrival(thread)` requires the lock owner. A non-last arrival in
`"arrivalCounted"` may release when `count < N`; the last arrival may release
only from `"arrivalOpen"`. It frees the lock and enters `"entryWait"`.

`PassEntry(thread)` requires `"entryWait"` and a positive entry-permit count.
It consumes exactly one permit and enters `"inside"`.

`AcquireDeparture(thread)` requires a real thread in `"inside"` and a free
lock. It acquires the lock and enters `"departureCS"`.

`RecordDeparture(thread)` requires that thread to own the lock in
`"departureCS"` and a positive count. It decrements `count` and moves to
`"departureCounted"`.

`OpenExit(thread)` requires the lock owner in `"departureCounted"`, `count = 0`,
and both turnstiles closed. It creates exactly `N` exit permits and moves the
owner to `"departureOpen"`.

`ReleaseDeparture(thread)` requires the lock owner. A non-last departure in
`"departureCounted"` may release when `count > 0`; the last departure may
release only from `"departureOpen"`. It frees the lock and enters `"exitWait"`.

`PassExit(thread)` requires `"exitWait"` and a positive exit-permit count. It
consumes exactly one permit, increments that thread's completion counter, and
returns it to `"outside"`.

All actions leave every unmentioned observable unchanged. `Next`
existentially chooses one declared action instance. Temporal stuttering is
provided only by `Spec`.

## Concurrency

At most one thread owns the accounting lock. Turnstile passage does not require
the lock, so already-waiting threads may drain a newly opened gate while its
opener still holds the lock. The entry and exit turnstiles are never open
together.

A thread may begin the next generation after passing the exit turnstile even
while other threads are still draining that turnstile. The two-turnstile
discipline must nevertheless prevent it from passing the next entry gate until
every thread has finished the prior generation and arrived again.

## Fairness

Use strong fairness for each thread's two lock-acquisition actions. Use weak
fairness for every other parameterized action. This prevents lock starvation
while retaining the split operational model.

## Properties

`Safety` includes type correctness, exclusive and phase-consistent lock
ownership, turnstile bounds and separation, exact phase-sensitive arrival and
completion accounting (acquiring the arrival lock precedes incrementing the
arrival counter), and the barrier property: no thread may complete generation
`r` before every thread has arrived at generation `r`.

`Liveness` requires that whenever a thread has begun a not-yet-completed
generation, it eventually completes that generation under the stated
fairness.

`StateConstraint` bounds all arrival and completion counters by `MaxRound`.

## Observable interface

Declare exactly the seven observable variables and ten parameterized actions
listed in the task manifest. Auxiliary variables and helper operators are
allowed.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`, defining every
required operator in the task manifest.
