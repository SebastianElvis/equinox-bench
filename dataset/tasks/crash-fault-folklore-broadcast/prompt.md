# Natural-language formalization task

## Model

Model asynchronous reliable broadcast by message diffusion among processes 1
through `N`, with clean crashes. Constants satisfy `N > 2*T` and
`T >= F >= 0`. Each process initially either did or did not receive an
abstract initial value from the broadcaster.

## State

Record the current set of correct processes, the number that have crashed,
each process's control state, each process's received echo set, and the global
set of echo messages sent by processes while correct. Initially every process
is correct, the crash count is zero, no echo has been sent or received, and
each process independently starts with or without the initial value. Also
provide a restricted initialization in which every process starts without it.

## Communication

An echo message is a sender identity paired with the echo tag. A noncrashed
process may replace its received set by any superset of its previous set that
is a subset of the global sent set. Messages are never removed from the global
sent set.

## Transitions

A step chooses a currently correct process, performs one receive update, and
then performs one of the following:

- If the process started with the initial value, it accepts and adds its echo.
- If it has not accepted and its updated received set is nonempty, it accepts
  and adds its echo.
- If fewer than `F` processes have crashed, it may crash: increment the crash
  count, mark its control state crashed, and remove it from the correct set.
- It may make no further state change after the receive update.

`Next` is exactly such a selected-process step.

## Faults

At most `F` clean process crashes occur. A crashed process takes no further
steps. There are no Byzantine messages. The receive abstraction models
asynchronous delivery from the append-only set of echoes already sent.

## Fairness

Require weak fairness of the aggregate noncrash receive-and-react behavior
over currently correct processes, both for the ordinary and no-broadcast
specifications. Crash itself is not required to occur.

## Properties

`TypeOK` gives the state domains. Unforgeability says that under restricted
no-broadcast initialization no correct process accepts. Correctness says that
if all correct processes begin with the initial value, eventually some
correct process accepts. Relay says that acceptance by one correct process
leads eventually to acceptance by all correct processes. The reliable-channel
property states that an echo sent by a correct process eventually remains in
every correct process's received set.

## Observable Interface

Expose the following names exactly:

- Constants: `N`, `T`, `F`
- Variables: `Corr`, `nCrashed`, `pc`, `rcvd`, `sent`
- Required operators: `Init`, `InitNoBcast`, `Next`, `Spec`,
  `SpecNoBcast`, `TypeOK`, `Unforg`, `UnforgLtl`, `CorrLtl`, `RelayLtl`,
  `ReliableChan`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the detailed model and action comments in the pinned
[crash-fault broadcast module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastFolklore/bcastFolklore.tla)
and its
[Chandra–Toueg artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastFolklore/README.md).
