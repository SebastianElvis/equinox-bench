# Natural-language formalization task

## Model

There are `N` workers numbered from zero through `N-1`, where `N`
is a positive integer. The workers form a logical ring.

Application messages are asynchronous. Their payloads are irrelevant,
so the model records the number of messages awaiting each receiver.

A received application message activates its receiver. An active
worker may send further messages or become passive.

A single control token circulates from worker `N-1` toward worker
zero. Worker zero initiates new probe rounds when the previous
round is inconclusive.

The protocol detects global termination by combining worker activity,
worker colors, the token color, and accumulated message credit.

## State

Expose exactly five observable variables.

- `active` maps each worker to a Boolean indicating whether it is
  currently active.
- `color` maps each worker to either `"white"` or `"black"`.
- `counter` maps each worker to an integer representing the number
  of messages it has sent minus the number it has received.
- `pending` maps each worker to the nonnegative number of messages
  awaiting that worker.
- `token` is a record representing the circulating control token.

The token record has exactly three fields.

- `token.pos` is a valid worker identifier.
- `token.q` is the accumulated integer credit.
- `token.color` is either `"white"` or `"black"`.

The color values are quoted strings. The token field names and their
representation are part of the observable interface.

In `Init`, each worker's activity and color are chosen
nondeterministically. All worker counters and pending-message counts
are zero.

The initial token position is chosen nondeterministically from all
workers. The initial token credit is zero and its color is black.

## Communication

Application messages are represented by receiver-specific pending
counts. Sending increments the destination's pending count and
receiving decrements it.

A worker cannot send an application message to itself.

The control token is separate from application messages. Token
movement does not change the number of pending application messages.

## Transitions

Every worker parameter must be a valid worker identifier.

`StartRound` requires the token to be at worker zero and at least
one of the following conditions to hold.

- The token is black.
- Worker zero is black.
- The sum of worker zero's counter and the token credit is positive.

The action moves the token to worker `N-1`, resets its credit to
zero and its color to white, and resets worker zero's color to
white. It leaves worker activity, counters, and pending-message
counts unchanged.

`PassToken(i)` requires a nonzero worker `i` that is passive and
currently owns the token.

The action moves the token to worker `i-1` and adds worker `i`'s
counter to the token credit. If worker `i` is black, the token
becomes black. Otherwise the token retains its previous color.
Worker `i` becomes white.

Token passage does not reset the worker's counter.

`Send(i)` requires worker `i` to be active and a distinct destination
worker to exist. It nondeterministically selects one destination
different from `i`, increments the sender's counter by one, and
increments the destination's pending-message count by one.

Sending does not change any worker's color or activity.

`Receive(i)` requires a positive pending-message count at worker `i`.
It removes one pending message, decrements worker `i`'s counter
by one, colors worker `i` black, and makes it active.

`Deactivate(i)` requires worker `i` to be active. It makes that worker
passive and changes no other observable state.

Every action leaves unmentioned state unchanged.

`Next` is exactly the disjunction of `StartRound`, all valid token
passage actions, and all valid instances of the application actions.

## Faults

There are no worker crashes, message corruption, or message loss.

Application actions may be delayed indefinitely. The model does not
require the application computation to terminate.

## Fairness

The token protocol consists of `StartRound` and the disjunction
of all valid instances of `PassToken(i)`.

Apply weak fairness to this combined token protocol action over
the five observable variables.

Do not impose separate fairness assumptions on individual token
actions or application actions.

`Spec` starts in `Init`, permits `Next` transitions and stuttering,
and includes the stated weak fairness assumption.

## Properties

`TypeOK` requires every observable variable and every token field
to have its declared type.

Actual termination holds when all workers are passive and every
pending-message count is zero.

Termination is detected exactly when all of the following conditions
hold.

- The token is at worker zero.
- The token is white.
- Worker zero is white.
- Worker zero is passive.
- The token credit plus worker zero's counter is zero.

`Safety` requires that detected termination implies actual
termination.

`Liveness` requires that whenever actual termination holds,
termination is eventually detected.

The liveness requirement does not require the application itself
to terminate.

For finite model checking, define `StateConstraint` using exactly
the following bounds.

- Each worker's counter is at most three.
- Each worker's pending-message count is at most three.
- The token credit is at most nine.

Do not add explicit lower bounds on worker counters or token
credit. These values are integers and may be negative.

The state constraint bounds model checking only. It does not
restrict the transition relation or the temporal specification.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `active`, `color`, `counter`, `pending`, `token`
- Actions: `StartRound`, `PassToken(i)`, `Send(i)`, `Receive(i)`, `Deactivate(i)`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, `StateConstraint`

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`.
Implement every required declaration in the observable interface.
Auxiliary operators are allowed.
