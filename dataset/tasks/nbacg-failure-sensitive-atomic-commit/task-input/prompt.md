# Natural-language formalization task

## Model

Model `N` processes numbered from one through `N`. Every process initially
votes `YES` or `NO`. The protocol is an asynchronous non-blocking atomic
commit algorithm with crashes and a Boolean failure-detector value for every
process.

## State

`V3` and `V5` count `NO` and `YES` votes sent by correct processes. `V4`
and `V6` bound possible `NO` and `YES` votes from processes that crash before
sending. `V2` and `V1` map each process to its received `YES` and `NO` vote
counts. `V8` is a fixed process-indexed Boolean map. `V7` is the process
control state.

Initially, all counters are zero, all received-count maps contain zero, every
control state is independently `YES` or `NO`, and every `V8` value is
independently Boolean. Use the exact status names `YES`, `NO`, `SENT`,
`ABORT`, `COMMIT`, and `BYZ`.

## Communication

Represent votes with aggregate counts, without message identities or order.
A process at `SENT` may receive one available `YES` or `NO` vote at a time.
Availability includes correct sends and the corresponding upper bound from
processes that crashed before sending. Include the source model's explicit
no-change receive case after all available votes have been received.

## Transitions

`A5` and `A6` are alternative initial predicates in which all processes vote
`NO` and `YES`, respectively. They initialize all other state as `Init` does.
`A4(i)` marks any process not already `BYZ` as `BYZ`. If its prior state is
`YES` or `NO`, increase the matching failed-send bound. `A9(i)` and
`A8(i)` require the matching initial vote and a false `V8[i]` value;
they move the process to `SENT` and increase the matching correct-send count.

`A7(i)` performs the count-based receive choices described above.
`A1(i)` moves a process still at `YES` or `NO` to `ABORT` when its
`V8[i]` value is true. `A2(i)` moves a process from `SENT` to
`ABORT` after it has received at least one `NO`. `A3(i)` moves a process
from `SENT` to `COMMIT` after it has received at least `N` `YES` votes and no
`NO` votes.

`Next` existentially chooses a process and one of `A4`, `A7`,
`A9`, `A8`, `A1`, `A2`, or `A3`, and also includes
the source model's no-change choice.

## Faults

Every process may crash at most once because `A4` excludes status `BYZ`.
There is no separate global crash bound and no recovery. The Boolean
`V8` map is fixed at initialization; preserve this source behavior and
do not add a transition that changes it. The model has no message loss,
duplication, or fabrication beyond its failed-send upper bounds.

## Fairness

Allow stuttering. `Spec` requires weak fairness for the existential choice of
`A7`, `A9`, `A8`, `A1`, `A2`, and `A3`. Do
not impose fairness on `A4`. `O6` and `O5` use the same fairness
condition with restricted all-yes and all-no initial states.

## Properties

`O9` types every counter, map, Boolean value, and control state.
`O4` is the process set from one through `N`. `O7` is the set of status names.
`O2` forbids one process at `COMMIT` while another is at `ABORT`.
`O1` says that an initial `NO` prevents every commit.
`O3` says that when all initial votes are `YES` and all initial
failure-detector values are false, no process later aborts. `O8`
says that if processes never crash and all failure-detector values remain
false, all processes eventually decide either `COMMIT` or `ABORT`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`
- Actions: `A1(i)`, `A2(i)`, `A3(i)`, `A4(i)`, `A5`, `A6`, `A7(i)`, `A8(i)`, `A9(i)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names and action parameters above. Auxiliary state is allowed.
