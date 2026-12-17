# Natural-language formalization task

## Model

Model a fair coordinator for shared and exclusive access by `NumActors` positive-numbered
actors. Multiple actors may read concurrently, at most one may write, and
reader and writer requests share one first-in-first-out queue.

## State

`V1` is the set of actors currently reading, `V3` is the set
currently writing, and `V2` is a sequence of request pairs. Each pair
contains the string `"read"` or `"write"` followed by an actor identifier.
Initially the active sets and queue are empty.

## Shared-memory interaction

The actor set is the range from 1 through `NumActors`. A sequence helper
returns the set of elements in a sequence. Two request predicates recognize
the `"read"` and `"write"` request types. Two waiting-set helpers identify the
actors that have each type of queued request.

Requests append to the queue. Only its head may be admitted. A reader at the
head may join the active readers when there is no writer; a writer at the
head may become active only when there are no readers or writers.

## Transitions

A read-request action takes an actor. It appends a read request if that actor
has no queued read request. A write-request action does the same for a write
request. A read-admission action adds the actor to `V1` and removes the queue
head. A write-admission action requires no readers, adds the actor to `V3`,
and removes the queue head. An aggregate admission action requires a nonempty
queue and no active writer. It dispatches the queue head to the matching
admission action. A stop-activity action removes an active reader or writer.
An aggregate stop action chooses any active actor. `Next` chooses a request,
admission, or stop transition.

## Faults

There are no crashes, cancellation, request loss, actor creation, reentrant
admission rules, or weak-memory effects.

## Fairness

The fairness condition requires weak fairness for each actor's read-request
and write-request action. It also requires weak fairness for the aggregate
admission and stop actions. The behavior specification includes these
fairness assumptions and permits stuttering.

## Properties

The type invariant checks active sets and request records. The safety property
prohibits readers and writers from being active together and permits at most
one writer. The liveness property requires every actor infinitely often to be
reading, writing, not reading, and not writing.

`O1` is the configured actor count, 3.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NumActors`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
