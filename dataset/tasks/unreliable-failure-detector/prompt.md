# Natural-language formalization task

## Model

Model `N` processes numbered by `Proc`, with at most `T` clean crash failures,
and an eventually perfect heartbeat failure detector. Each correct process has
a finite local clock. Environmental ticks impose partial-synchrony bounds:
`DELTA` on message delay and `PHI` on the pause between correct-process steps.

## State

For the communication layer, `inTransit` is a set of age-stamped heartbeat
boxes and `inDelivery` is the set delivered in the current step. For process
`i`, `suspected[i]` is its suspected-process set; `delta[i][j]` is its adaptive
timeout for `j`; `fromLastHeard[i][j]` is elapsed local time since hearing
from `j`; `localClock[i]` is its clock; and `outgoingMessages[i]` is its
current heartbeat batch. The environment records `procPause`, last action
`moved`, crash map `failed`, and failure count `F`.

Initially there are no messages or suspicions, all adaptive timeouts are
`d0`, clocks and pauses are zero, every process is nonfailed, and `F` is zero.

## Communication

Every heartbeat has sender, receiver, and type `"alive"`. At a send point, a
correct process creates one heartbeat for every process; the channel places
heartbeats destined for correct processes into age-zero boxes. A receive step
nondeterministically delivers any subset addressed to its receiver. An
environment tick increments the ages of undelivered boxes.

## Transitions

- `Crash` nondeterministically crashes one nonfailed process while `F < T`,
  marks its last action as a crash, and makes its pause sentinel negative.
- `EnvTick` is enabled only after some process stepped in the current global
  tick. It ages messages, resets per-tick movement marks, and increments the
  pauses of correct processes.
- `ProcTick` chooses one process. Messages addressed to a crashed process may
  be discarded without detector progress. A correct process that has not
  moved during this global tick performs exactly one clock-selected action:
  send heartbeats, predict failures, or receive messages.
- Sending and receiving advance the local clock and elapsed-hearing counters.
  Receiving a heartbeat removes its sender from suspicion; if that sender had
  been suspected, increase its adaptive timeout. Prediction suspects `j`
  exactly when elapsed time since hearing from `j` exceeds its timeout.
- `Next` combines those actions and admits only successor states satisfying
  the `DELTA` message-age and `PHI` process-pause constraints.

## Faults

Crashes are permanent and clean; crashed processes take no detector steps.
Messages to correct processes are delayed nondeterministically within the
partial-synchrony bound. There is no Byzantine behavior, message corruption,
or recovery.

## Fairness

`Spec` permits stuttering and weakly fairly schedules the constrained
environment/process progress action. Crashes themselves are not required.

## Properties

`TypeOK` checks all channel, detector, timing, and failure domains.
`StrongCompleteness` says that eventually every crashed process is permanently
suspected by every correct process. `EventuallyStrongAccuracy` says that
eventually no correct process suspects another correct process.

## Observable Interface

- Constants: `N, T, d0, SendPoint, PredictPoint, DELTA, PHI`
- Derived sets: `Proc, Messages, Boxes`
- Variables: `inTransit, inDelivery, suspected, delta, fromLastHeard,
  localClock, outgoingMessages, procPause, moved, failed, F`
- Required actions and operators: `Init, Crash, SomeLocallyTicked, EnvTick,
  OnlyMessagesForCorrectProcesses(msgs), ProcTick, PHIConstraint,
  PHIConstraint1, DELTAConstraint, Next, Spec, TypeOK, StrongCompleteness,
  EventuallyStrongAccuracy`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[environment/controller model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/EnvironmentController.tla),
[detector module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/EPFailureDetector.tla),
[aged-channel module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/Age_Channel.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/README.md).
