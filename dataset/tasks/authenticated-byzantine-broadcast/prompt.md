# Natural-language formalization task

## Model

Model one round of asynchronous authenticated reliable broadcast among
processes 1 through `N`. At most `T` processes may be Byzantine and exactly
`F` are selected as faulty in each initial state, with `N > 3*T` and
`T >= F >= 0`. Rather than model the broadcaster, each correct process starts
in a local state saying whether it received the broadcaster's initial value.

## State

Partition the processes into immutable correct and faulty sets. For every
process, record a local state: did not receive the initial value, received the
initial value, echoed but not accepted, or accepted. Record each process's set
of received authenticated echo messages and the global set of echo messages
sent by correct processes. Initially no echo is sent or received; the local
initial-receipt state is chosen independently for every process. Also provide
the restricted initialization in which every process starts without the
initial value.

## Communication

An echo message identifies its authenticated sender. In a receive step, a
correct process nondeterministically enlarges its received set with any subset
of echoes already sent by correct processes plus any subset of all echoes
that faulty identities could forge on their own behalf. Faulty processes
cannot forge a correct sender's identity. Messages already received are never
removed.

## Transitions

A step for a correct process first performs such a receive and then performs
exactly one applicable local reaction:

- A process that initially received the value and has not echoed adds its own
  echo and enters the echoed state.
- A process that has not echoed and has received at least `N - 2*T` but fewer
  than `N - T` distinct echoes adds its own echo and enters the echoed state.
- A process that has not echoed and has received at least `N - T` distinct
  echoes adds its own echo and accepts.
- A process that already echoed accepts after receiving at least `N - T`
  distinct echoes, without sending another echo.

`Next` chooses one correct process or stutters.

## Faults

Faulty identities may contribute arbitrary authenticated echoes bearing only
their own identities. Correct processes follow the protocol. Process sets do
not change after initialization, and channels do not lose correct echoes.

## Fairness

For the ordinary behavior, require weak fairness of the aggregate correct-
process step when receiving only messages from correct senders. The
no-broadcast safety behavior needs no fairness.

## Properties

`TypeOK` gives the state domains and `FCConstraints` records the partition and
cardinality assumptions. Correctness requires that if all correct processes
initially receive the value, eventually all accept. Relay requires that once
one correct process accepts, eventually all correct processes accept.
Unforgeability requires that when no correct process initially receives the
value, no correct process ever accepts.

## Observable Interface

Expose the following names exactly:

- Constants: `N`, `T`, `F`
- Variables: `Corr`, `Faulty`, `pc`, `rcvd`, `sent`
- Required operators: `Init`, `InitNoBcast`, `Next`, `Spec`,
  `SpecNoBcast`, `TypeOK`, `FCConstraints`, `CorrLtl`, `RelayLtl`,
  `UnforgLtl`, `Unforg`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the detailed model and action comments in the pinned
[authenticated Byzantine broadcast module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla)
and the cited
[Srikanth–Toueg artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/README.md).
