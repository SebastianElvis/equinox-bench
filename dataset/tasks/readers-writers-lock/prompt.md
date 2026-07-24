# Natural-language formalization task

## Model

Model a fair readers–writers coordinator for `NumActors` positive-numbered
actors. Multiple actors may read concurrently, at most one may write, and
reader and writer requests share one first-in-first-out queue.

## State

`readers` is the set of actors currently reading, `writers` is the set
currently writing, and `waiting` is a sequence of request pairs. Each pair
contains the string `"read"` or `"write"` followed by an actor identifier.
Initially the active sets and queue are empty.

## Shared-memory interaction

`Actors` is the range from 1 through `NumActors`. `ToSet(s)` returns the set of
elements occurring in a sequence. `read(s)` and `write(s)` recognize request
types, while `WaitingToRead` and `WaitingToWrite` identify actors having each
kind of queued request.

Requests append to the queue. Only its head may be admitted. A reader at the
head may join the active readers when there is no writer; a writer at the
head may become active only when there are no readers or writers.

## Transitions

`TryRead(actor)` appends a read request if that actor has no queued read
request. `TryWrite(actor)` analogously appends a write request. `Read(actor)`
adds the actor to `readers` and removes the queue head. `Write(actor)` requires
no readers, adds the actor to `writers`, and removes the head.
`ReadOrWrite` requires a nonempty queue and no active writer, then dispatches
its head to `Read` or `Write`. `StopActivity(actor)` removes an active reader
or writer, and `Stop` chooses any active actor. `Next` chooses a request,
admission, or stop transition.

## Faults

There are no crashes, cancellation, request loss, actor creation, reentrant
admission rules, or weak-memory effects.

## Fairness

`Fairness` requires weak fairness for each actor's `TryRead` and `TryWrite`,
and for the aggregate `ReadOrWrite` and `Stop` actions. `Spec` includes these
fairness assumptions and permits stuttering.

## Properties

`TypeOK` checks active sets and request records. `Safety` prohibits readers
and writers from being active together and permits at most one writer.
`Liveness` requires every actor infinitely often to be reading, writing, not
reading, and not writing.

## Observable Interface

Expose exactly:

- Constant: `NumActors`
- Variables: `readers`, `writers`, `waiting`
- Actions: `TryRead(actor)`, `TryWrite(actor)`, `Read(actor)`,
  `Write(actor)`, `ReadOrWrite`, `StopActivity(actor)`, `Stop`
- Operators: `Actors`, `ToSet(s)`, `read(s)`, `write(s)`, `WaitingToRead`,
  `WaitingToWrite`, `Init`, `Next`, `Fairness`, `Spec`, `TypeOK`, `Safety`,
  `Liveness`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[readers–writers protocol](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters/ReadersWriters.tla),
[checker module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters/MC.tla),
and [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters/manifest.json).
