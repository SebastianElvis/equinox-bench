# FIFO Readers–Writers

## Model

`NumActors` is a positive integer. `Actors` is `1..NumActors`. Each request
has mode `"read"` or `"write"` and an actor. A single FIFO queue provides
fair service. The finite source model defines `n == 3` and substitutes it for
`NumActors`.

## State

Expose `readers`, `writers`, and `waiting` with the exact interface types.
Initially both active sets and the request queue are empty.

The queue contains pairs in `{"read", "write"} \X Actors`. The mode values
are quoted strings with exactly those spellings.

## Shared-memory interaction

Actors coordinate through the active sets and the shared FIFO waiting
sequence. The model has no messages.

## Transitions

Every parameter `actor` is required to belong to `Actors`.

- `TryRead(actor)` appends `<<"read", actor>>` when that actor has no queued
  read request. `TryWrite(actor)` does the same for a write request.
- `Read(actor)` admits the read request at the queue head. `Write(actor)`
  admits the write request only when there is no active reader.
- `ReadOrWrite` requires a nonempty queue and no active writer. It examines
  only the head and selects `Read` or `Write` from its mode.
- `StopActivity(actor)` removes the actor from `readers` when it is a reader.
  Otherwise, it removes the actor from `writers`.
- `Stop` selects one actor from the union of the active sets.

Every action leaves unmentioned state unchanged.

## Faults

The model has no actor failures, request loss, cancellation, or spurious
service.

## Fairness

Every parameterized request action, `ReadOrWrite`, and `Stop` are weakly fair.

## Properties

`TypeOK` checks the source state types. `Safety` excludes simultaneous readers
and writers and permits at most one writer. `Liveness` requires every actor to
be in and out of each active mode infinitely often under the stated fairness.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NumActors`
- Variables: `readers`, `waiting`, `writers`
- Actions: `ReadOrWrite`, `Stop`, `StopActivity(actor)`, `TryRead(actor)`, `TryWrite(actor)`
- Operators: `Actors`, `Fairness`, `Init`, `Liveness`, `Next`, `Read(actor)`, `Safety`, `Spec`, `ToSet(s)`, `TypeOK`, `WaitingToRead`, `WaitingToWrite`, `Write(actor)`, `n`, `read(s)`, `write(s)`

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Use direct TLA+.
