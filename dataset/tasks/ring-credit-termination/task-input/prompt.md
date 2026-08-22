# Circulating-credit termination detector

## Model

There are `N > 0` workers numbered `0` through `N-1` in a logical ring.
Application messages are asynchronous. Their payloads are irrelevant, so only
the number awaiting each receiver is modeled. A received message activates its
receiver. An active worker may send more messages or become passive.

A single control token circulates from worker `N-1` down to worker `0`.
Worker `0` starts a new probe round. The protocol detects global termination
only after a complete, conclusive circulation.

Use `Worker` as the public type alias for the integers from zero through
`N-1`. Use `Color` as the public type alias for `"white"` and `"black"`.

The values `"white"` and `"black"` are exact quoted TLA+ strings, not unquoted
model values. Use the observable variables and parameterized action names
declared in `interface.yaml` without renaming them.

## State

- `active \in [Worker -> BOOLEAN]`; `active[i]` says whether worker `i` is
  active.
- `color \in [Worker -> Color]`; `color[i]` is worker `i`'s current color.
- `counter \in [Worker -> Int]`; `counter[i]` is the number of messages sent by
  `i` minus the number of messages received by `i`. It may be negative.
- `pending \in [Worker -> Nat]`; `pending[i]` is the number of messages
  currently awaiting worker `i`.
- `tokenPos \in Worker`, `tokenSum \in Int`, and `tokenColor \in Color` are
  the token owner, accumulated credit, and accumulated color.

Initially, each worker's activity and color are chosen nondeterministically.
Every counter and pending-message count is zero. The token is at worker zero,
has sum zero, and is black.

## Communication

Application messages use one pending-message count for each receiver. The
control token moves through the logical ring. Message and token payloads do
not use a separate queue.

## Transitions

- `Send(i,j)` is enabled exactly when `i` is active and `i # j`. It increments
  `counter[i]` and `pending[j]`, changing no other observable state.
- `Receive(i)` is enabled exactly when `pending[i] > 0`. It removes one pending
  message, decrements `counter[i]`, colors `i` black, and makes `i` active.
- `Deactivate(i)` is enabled exactly when `i` is active. It makes `i` passive
  and changes nothing else.
- `PassToken(i)` is enabled exactly when `i` is nonzero, owns the token, and is
  passive. It moves the token to `i-1`, adds `counter[i]` to `tokenSum`, makes
  the token black if worker `i` is black (otherwise retaining the token's
  previous color), and resets worker `i` to white.
- `StartRound` is enabled exactly when the token is at worker zero and the
  previous round is inconclusive: the token is black, worker zero is black, or
  `counter[0] + tokenSum > 0`. It moves the token to `N-1`, resets its sum to
  zero and color to white, and resets worker zero to white.

`Next` is precisely the disjunction of these actions over their declared
domains. Stuttering is supplied by `Spec`, not by `Next`.

## Faults

Workers do not fail. Application messages are not lost. The model permits
arbitrary message delay.

## Fairness

Let the system-token action be `StartRound` or any `PassToken(i)`. `Spec` is
`Init /\ [][Next]_vars` with weak fairness for that disjunction as a whole.
Application actions have no fairness assumption.

## Properties

The system has terminated when every worker is passive and every `pending`
count is zero. Termination is detected when the token is white at worker zero,
worker zero is passive and white, and `counter[0] + tokenSum = 0`.

- `Safety` states that detection implies actual termination.
- `Liveness` states that actual termination leads to detection.
- `TypeOK` gives the exact observable types.

For finite TLC evaluation, define `StateConstraint` to require every pending
count to be at most one, every counter to lie in `-1..1`, and `tokenSum` to lie
in `-N..N`. This constraint bounds exploration only; it is not part of `Spec`.

## Observable Interface

Define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`. You may add helpers or auxiliary state, but the required
observable variables and actions must keep their exact names and signatures.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`.
