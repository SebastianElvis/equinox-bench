# Natural-language formalization task

## Model

Model `N` processes numbered from one through `N`. Every process initially
votes `YES` or `NO`. The protocol is an asynchronous non-blocking atomic
commit algorithm with crashes and a Boolean failure-detector value for every
process.

## State

Use the exact variables `nSntNo`, `nSntYes`, `nSntNoF`, `nSntYesF`,
`nRcvdYes`, `nRcvdNo`, `someFail`, and `pc`. The send variables count votes
sent by correct processes or the possible votes of processes that crash
before sending. The receive variables map each process to its received vote
counts. `someFail` is a process-indexed Boolean map selected at initialization
and then left unchanged. `pc` is the process control state.

Initially, all counters are zero, all received-count maps contain zero, every
control state is independently `YES` or `NO`, and every `someFail` value is
independently Boolean. Use the exact status names `YES`, `NO`, `SENT`,
`ABORT`, `COMMIT`, and `BYZ`.

## Communication

Represent votes with aggregate counts, without message identities or order.
A process at `SENT` may receive one available `YES` or `NO` vote at a time.
Availability includes correct sends and the corresponding upper bound from
processes that crashed before sending. Include the source model's explicit
no-change receive case after all available votes have been received.

## Transitions

`Crash(i)` marks any process not already `BYZ` as `BYZ`. If its prior state is
`YES` or `NO`, increase the matching failed-send bound. `SendYes(i)` and
`SendNo(i)` require the matching initial vote and a false `someFail[i]` value;
they move the process to `SENT` and increase the matching correct-send count.

`Receive(i)` performs the count-based receive choices described above.
`AbortNoYes(i)` moves a process still at `YES` or `NO` to `ABORT` when its
`someFail[i]` value is true. `AbortSent(i)` moves a process from `SENT` to
`ABORT` after it has received at least one `NO`. `Commit(i)` moves a process
from `SENT` to `COMMIT` after it has received at least `N` `YES` votes and no
`NO` votes.

`Next` existentially chooses a process and one of `Crash`, `Receive`,
`SendYes`, `SendNo`, `AbortNoYes`, `AbortSent`, or `Commit`, and also includes
the source model's no-change choice.

## Faults

Every process may crash at most once because `Crash` excludes status `BYZ`.
There is no separate global crash bound and no recovery. The Boolean
`someFail` map is fixed at initialization; preserve this source behavior and
do not add a transition that changes it. The model has no message loss,
duplication, or fabrication beyond its failed-send upper bounds.

## Fairness

Allow stuttering. `Spec` requires weak fairness for the existential choice of
`Receive`, `SendYes`, `SendNo`, `AbortNoYes`, `AbortSent`, and `Commit`. Do
not impose fairness on `Crash`. `SpecYes` and `SpecNo` use the same fairness
condition with restricted all-yes and all-no initial states.

## Properties

`TypeOK` types every counter, map, Boolean value, and control state.
`AgrrLtl` forbids one process at `COMMIT` while another is at `ABORT`.
`AbortValidityLtl` says that an initial `NO` prevents every commit.
`CommitValidityLtl` says that when all initial votes are `YES` and all initial
failure-detector values are false, no process later aborts. `TerminationLtl`
says that if processes never crash and all failure-detector values remain
false, all processes eventually decide either `COMMIT` or `ABORT`.

## Observable Interface

Expose constant `N`; variables `nSntNo`, `nSntYes`, `nSntNoF`, `nSntYesF`,
`nRcvdYes`, `nRcvdNo`, `someFail`, and `pc`; and operators `Proc`, `Status`,
`vars`, `Init`, `InitYes`, `InitNo`, `Crash(i)`, `Receive(i)`, `SendYes(i)`,
`SendNo(i)`, `AbortNoYes(i)`, `AbortSent(i)`, `Commit(i)`, `Next`, `Spec`,
`SpecYes`, `SpecNo`, `TypeOK`, `AgrrLtl`, `AbortValidityLtl`,
`CommitValidityLtl`, and `TerminationLtl`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters above. Auxiliary state is allowed.

## Source record
Grounded in the pinned [official executable model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/nbacg_guer01.tla),
[TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/nbacg_guer01.cfg),
and [source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/README.md).
