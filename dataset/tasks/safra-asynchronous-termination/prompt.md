# Natural-language formalization task

## Model

Model Safra's asynchronous termination detector on a directed logical ring of
`N` nodes numbered `0` through `N-1`. Application messages are reliable and
unordered. A control token circulates from node `N-1` down to node `0`.

## State

`active[i]` records whether node `i` can send application messages.
`pending[i]` counts messages in transit to `i`. `counter[i]` is messages sent
by `i` minus messages received by `i`. Each node has `color[i]`, either white
or black. `token` contains `pos`, integer sum `q`, and a white/black color.

Initially node activity and color are arbitrary, counters and pending-message
counts are zero, and a black token with zero sum is at an arbitrary node.

## Communication

An active node may send to any different node, incrementing its local counter
and the recipient's pending count. Receiving consumes one pending message,
decrements the receiver's counter, activates the receiver, and colors it
black. Message contents and order are abstracted away.

## Transitions

- `SendMsg(i)`, `RecvMsg(i)`, and `Deactivate(i)` model the application
  environment. An active node may become inactive nondeterministically.
- `PassToken(i)` is enabled for an inactive nonzero node holding the token. It
  moves the token to `i-1`, adds `counter[i]` to its sum, makes the token black
  if either the token or node was black, and resets node `i` to white.
- `InitiateProbe` is enabled at node 0 when the previous circulation is
  inconclusive: the token is black, node 0 is black, or the token sum plus
  node 0's counter is positive. It launches a fresh white, zero-sum token at
  node `N-1` and resets node 0 to white.
- `System` is the token subsystem, `Environment` is the application
  subsystem, and `Next` permits either.

## Faults

Nodes do not fail and messages are not lost, duplicated, or corrupted.
Application and token steps may be delayed by interleaving.

## Fairness

`Spec` permits stuttering and requires weak fairness of `System`; it imposes
no fairness on application sending, receiving, or deactivation.

## Properties

`terminationDetected` holds when a white token returns to inactive white node
0 with its sum plus node 0's counter equal to zero. `Termination` means every
node is inactive and no messages are pending. `TerminationDetection` prevents
false detection. `Inv` combines global message accounting with token position,
sum, activity, and color alternatives; `TypedInv` adds `TypeOK`. `Liveness`
requires termination eventually to lead to detection. `TDSpec` is the
abstract termination-detector behavior refined by this algorithm.

## Observable Interface

- Constant and derived sets: `N, Node, Color, Token`
- Variables: `active, color, counter, pending, token`
- Required actions: `InitiateProbe, PassToken(i), SendMsg(i), RecvMsg(i),
  Deactivate(i)`
- Required operators: `TypeOK, Init, System, Environment, Next, Spec,
  StateConstraint, terminationDetected, Sum(f, S), B, Termination,
  TerminationDetection, Rng(a, b), Inv, TypedInv, Liveness, TDSpec`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[Safra algorithm module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998.tla),
[abstract termination detector](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/AsyncTerminationDetection.tla),
[artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/README.md),
and [EWD 998 manuscript](https://www.cs.utexas.edu/users/EWD/ewd09xx/EWD998.PDF).
