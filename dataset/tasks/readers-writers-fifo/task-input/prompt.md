# FIFO Readers–Writers

## Model

`Actor` is a finite nonempty set. Each request has mode `"read"` or `"write"`
and an actor. A single FIFO queue provides starvation-free service.

## State

Expose `readers`, `writers`, and `waiting` with the exact interface types.
Initially both active sets and the request queue are empty.

The representations are exact: `Mode == {"read", "write"}` and
`Request == Mode \X Actor`; therefore `waiting \in Seq(Request)`. The mode
values are quoted strings with exactly those spellings.

## Shared-memory interaction

Actors coordinate through the active sets and the shared FIFO waiting
sequence. The model has no messages.

## Transitions

Every parameter `a` is required to belong to `Actor`.

- `RequestRead(a)` appends `<<"read", a>>` exactly when no queued read request
  already belongs to `a`. It does not change either active set.
- `RequestWrite(a)` analogously appends `<<"write", a>>` exactly when no queued
  write request already belongs to `a`.
- `Admit` requires a nonempty queue and no active writer. It examines only the
  head. A read head is removed and its actor is added to `readers`. A write head
  additionally requires no active readers; it is removed and its actor is
  added to `writers`. Requests behind an incompatible head cannot bypass it.
- `Finish(a)` requires `a` to be active. If it is a reader, remove it from
  `readers`; otherwise remove it from `writers`.

Every action leaves unmentioned state unchanged.

## Faults

The model has no actor failures, request loss, cancellation, or spurious
service.

## Fairness

Every parameterized request action, `Admit`, and every enabled `Finish(a)` are
weakly fair.

## Properties

`Safety` includes type correctness, excludes simultaneous readers and writers,
and permits at most one writer. `Liveness` requires every actor to be in and
out of each active mode infinitely often under the stated fairness.

## Observable Interface

Use all variables, action signatures, and required operators exactly as listed
in `interface.yaml`. Auxiliary state is allowed.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Use direct TLA+.
