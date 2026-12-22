# Natural-language formalization task

## Model

`NumActors` is a positive integer. Actor identifiers are the integers
from 1 through `NumActors`, inclusive.

Multiple actors share a resource that permits concurrent readers and
exclusive access by a single writer. A single FIFO queue determines
the order in which read and write requests are admitted.

Each request consists of a mode and an actor identifier. The mode is
either `"read"` or `"write"`.

## State

The system exposes three observable variables.

- `readers` is the set of actors currently reading.
- `writers` is the set of actors currently writing.
- `waiting` is a sequence of pending requests in FIFO order.

Each element of `waiting` is an ordered pair whose first component is
the mode string and whose second component is the actor identifier.
The mode strings must retain their exact spelling and capitalization.

In `Init`, both active sets are empty and the request queue is empty.

## Shared-memory interaction

All actors operate on the same active sets and request queue. Each
transition updates the shared state atomically.

An actor may have at most one queued read request and at most one
queued write request. Requests of different modes from the same actor
may coexist in the queue.

An actor may issue a new request while it is already active, provided
that the queue does not contain another request from that actor in
the same mode.

## Transitions

Every parameter `a` must be a valid actor identifier.

`RequestRead(a)` is enabled exactly when the queue contains no read
request from `a`. It appends a pair consisting of the string `"read"`
and actor `a` to the tail of `waiting`. Both active sets remain
unchanged.

`RequestWrite(a)` is enabled exactly when the queue contains no write
request from `a`. It appends a pair consisting of the string `"write"`
and actor `a` to the tail of `waiting`. Both active sets remain
unchanged.

`Admit` requires a nonempty queue and an empty `writers` set. It
examines only the first request in `waiting`.

- If the head is a read request, remove the head and add its actor
  to `readers`. The writer set remains unchanged.
- If the head is a write request, admission additionally requires an
  empty `readers` set. Remove the head and add its actor to `writers`.
  The reader set remains unchanged.

A request behind an incompatible head cannot bypass it. Admitting a
read request from an actor already in `readers` still consumes that
request.

`Finish` is enabled whenever at least one actor is active. It
nondeterministically selects one actor from the union of `readers`
and `writers`. If the selected actor is reading, remove it from
`readers`. Otherwise remove it from `writers`. The other active set
and the entire request queue remain unchanged.

`Next` is exactly the disjunction of all valid instances of
`RequestRead(a)` and `RequestWrite(a)`, together with `Admit`
and `Finish`.

Every action leaves unmentioned state unchanged.

## Faults

There are no crashes, message losses, or resource failures.

## Fairness

For every actor `a`, impose weak fairness separately on
`RequestRead(a)` and `RequestWrite(a)`.

Impose weak fairness on `Admit` and on the complete `Finish` action.

The fairness obligation for `Finish` applies to the nondeterministic
choice of an active actor as a whole. Do not impose a separate
fairness obligation on the termination of each individual actor.

All fairness conditions are defined over the three observable
variables.

`Spec` starts in `Init`, permits `Next` transitions and stuttering,
and includes exactly the stated fairness assumptions.

## Properties

`TypeOK` requires both `readers` and `writers` to be subsets of the
actor domain. It also requires `waiting` to be a sequence of pairs
containing a valid mode string and a valid actor identifier.

`Safety` requires both of the following conditions.

- Readers and writers are never active simultaneously.
- At most one writer is active at any time.

`Liveness` requires all four of the following conditions for every
actor under the stated fairness assumptions.

- The actor belongs to `readers` infinitely often.
- The actor belongs to `writers` infinitely often.
- The actor is absent from `readers` infinitely often.
- The actor is absent from `writers` infinitely often.

These temporal properties must be checked under `Spec`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NumActors`
- Variables: `readers`, `writers`, `waiting`
- Actions: `RequestRead(a)`, `RequestWrite(a)`, `Admit`, `Finish`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`.
Implement every required declaration in the observable interface.
Auxiliary operators are allowed.