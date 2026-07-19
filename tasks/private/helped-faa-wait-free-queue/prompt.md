# Helped fetch-and-increment queue

Write an executable TLA+ or PlusCal specification of the bounded queue
protocol below. The description is complete for the benchmark abstraction;
do not assume implementation details that are not stated here.

## Model

`Thread` is a finite set with at least two members and `Value` is a finite,
nonempty set. Each thread performs at most one operation. `MaxTicket` bounds
the represented prefix of an otherwise unbounded array. `RetryLimit` is the
number of failed fast attempts tolerated before publishing a request, and
`MaxActive` bounds how many operations may be simultaneously in flight in a
checked state; idle and completed threads are not in flight.

The distinguished constants `NoValue`, `EmptyResult`, `OkResult`,
`EmptyCell`, `SkippedCell`, and `NoThread` are pairwise distinct and are
outside the ordinary value or thread sets as appropriate.

All shared-memory steps below are atomic. The model is sequentially
consistent. Threads do not crash.

## State

The exact observable variables and their types are listed in `task.yaml`.
The named aliases `Phase`, `OpKind`, `RequestStage`, `MaybeValue`,
`ResultDomain`, `CellDomain`, `MaybeThread`, `Ticket`, `CellPosition`, and
`AllocationIndex` are closed, exact types; do not add phase, operation, or
request-stage values. `completed` has type `Seq(Thread)`, and its required
duplicate-freedom is a safety property rather than an informal type modifier.
Use these phase strings:

`idle`, `reserving`, `trying`, `waiting`, and `complete`.

Use these request-stage strings:

`inactive`, `announced`, `claimed`, `reserved`, `installed`, and `done`.

Initially every thread is idle with no operation, argument, result, ticket,
request, or helper. Both shared allocation indices are one. Every represented
cell is `EmptyCell`, is not taken, and contains no installed enqueue or
dequeue request. The completion sequence is empty.

## Operations and fast path

`BeginEnqueue(p,v)` starts an enqueue by idle thread `p` with argument `v`.
`BeginDequeue(p)` starts a dequeue. Either action moves the thread to
`reserving`, clears its result and request state, and sets its retry count to
zero.

`ReserveEnqueue(p)` atomically returns the current `enqIndex` as `p`'s
positive ticket and increments the index. `ReserveDequeue(p)` does the same
with `deqIndex`. Reservation is disabled when the next index is outside the
represented prefix. A reservation moves the caller to `trying`.

An enqueue in `trying` may perform `PublishFast(p)` exactly when its ticket's
cell is `EmptyCell`. It deposits its input value and completes with
`OkResult`.

A dequeue in `trying` may perform `TakeFast(p)` when its ticket's cell holds
an untaken ordinary value and every lower-numbered cell is already settled:
each lower cell is either `SkippedCell` or contains a taken value. It marks
the cell taken, returns its value, and completes.

A dequeue in `trying` may perform `ObserveEmpty(p)` when its cell is empty
and `enqIndex` has not advanced past its ticket. This proves that no enqueue
has reserved that position. The action changes the cell to `SkippedCell`,
returns `EmptyResult`, and completes.

A trying operation is blocked when none of its corresponding fast success
actions is enabled. If it has used fewer than `RetryLimit` retries,
`RetryFast(p)` increments its retry count, clears its ticket, and returns it
to `reserving`. Once the retry limit is reached, the thread uses
`AnnounceSlow(p)` instead.

## Helping slow path

`AnnounceSlow(p)` publishes a request containing the original operation and
argument. It clears the request ticket and result, clears its helper, changes
the request stage to `announced`, and changes `p`'s phase to `waiting`.

Any thread `h`, including the requester, may perform `ClaimRequest(h,p)` for
an announced request with no helper. The request becomes `claimed` and
records `h`.

Only the recorded helper may advance a request. `HelpReserve(h,p)` performs
the appropriate fetch-and-increment on behalf of `p`, stores the returned
ticket in `reqTicket[p]`, and changes the request stage to `reserved`.

`HelpInstall(h,p)` installs an enqueue request only in an `EmptyCell`; it
installs a dequeue request in any reserved cell. The matching per-cell
request variable records `p`, and the request becomes `installed`. A cell
cannot contain a different request of the same kind.

If a reserved enqueue cell is no longer empty, or a reserved dequeue cell is
already skipped or taken, `HelpRetry(h,p)` clears the request ticket and
returns the request to `claimed`, so the same helper must reserve another
position.

For an installed enqueue request, `HelpComplete(h,p)` deposits the original
input value into its still-empty cell, writes `OkResult`, and makes the
request `done`.

For an installed dequeue request, `HelpComplete(h,p)` has two cases. It may
claim and return an untaken ordinary value only when all lower cells are
settled. Or, if the cell is empty and `enqIndex` has not advanced past its
ticket, it marks the cell skipped and writes `EmptyResult`. Either case makes
the request `done`.

`FinishHelped(p)` is performed by the waiting requester after its request is
done. It copies `reqResult[p]` to `output[p]`, changes its phase to
`complete`, and appends `p` to `completed`.

Every direct fast completion also appends its thread exactly once to
`completed`.

## Fairness and properties

`Spec` must be `Init /\ [][Next]_vars` plus weak fairness, separately for
each thread or request, for:

- both ticket-reservation actions;
- the disjunction of all applicable fast success, retry, and slow-announcement
  actions;
- the existence of some helper claiming each announced request;
- the existence of the recorded helper performing reservation, installation
  or slow retry, and completion;
- `FinishHelped`.

`TypeOK` states the exact observable types. `Safety` must imply that cells
are consumed in increasing settled order, skipped cells are never taken,
installed requests agree with their request ticket and kind, no thread
completes twice, successful enqueue results retain their deposited value,
and successful dequeue results came from a taken cell.

`Liveness` states that every started operation eventually reaches
`complete`. `StateConstraint` enforces `MaxActive`.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. You may add
helper operators or auxiliary state but must preserve the observable API and
action signatures from `task.yaml`.
