# Recoverable certificate-based atomic commit

## Model

`RM` is a finite nonempty set of resource managers. `Primary` and `Backup` are
distinct coordinator identities outside `RM`. `MaxEpoch` and `MaxCrashes` are
positive integers. All state explicitly described as persistent survives
crash and recovery.

The observable interface in `task.yaml` defines the closed aliases
`Coordinator`, `Actor`, `Epoch`, `CoordinatorPhase`, `Vote`, `RMState`,
`Decision`, `TerminalDecision`, `Message`, and `CrashCount`. These are exact:
do not add lifecycle, vote, or decision strings, and do not represent any of
the quoted values as unquoted model values.

## State

`up` records which actors are running. `epoch` and `leader` identify the
currently authorized coordinator. `coordPhase` is `"collecting"` or
`"decided"` for that current epoch.

Each participant's persistent `rmVote` is `"none"`, `"yes"`, or `"no"`.
Its persistent `rmState` is `"working"`, `"prepared"`, `"committed"`, or
`"aborted"`.

`reports` is the set collected in the current epoch. `observedVote` and
`observedState` are the corresponding volatile snapshots. Each coordinator's
persistent `coordDecision` is `"none"`, `"commit"`, or `"abort"`.

`messages` is a monotone set of durable decision announcements with `epoch`,
`decision`, and `target` fields. `crashes` counts consumed crash actions.

Initially all actors are up; epoch zero is led by `Primary`; the current phase
is collecting; votes and decisions are none; participant states are working;
reports and messages are empty; observations contain none votes and working
states; and no crash has occurred.

## Transitions

`CastYes(rm)` requires a running participant in working state with no prior
vote. It persistently records yes and moves the participant to prepared.

`CastNo(rm)` has the analogous guard and persistently records no while moving
the participant to aborted.

`ReportState(coordinator, rm)` requires both actors running, the coordinator to
be the current leader in collecting phase, and either the participant not yet
reported in this epoch or its persistent vote/state to have changed since the
last snapshot. It adds the participant to `reports` and refreshes its current
persistent vote and state.

`DecideCommit(coordinator)` requires the running current leader in collecting
phase. It may commit after a complete report set whose observed votes are all
yes, or after collecting committed evidence from at least one participant. It
persistently records commit for that coordinator and changes the current phase
to decided.

`DecideAbort(coordinator)` requires the running current leader in collecting
phase, a complete report set, no observed committed participant, and at least
one observed no vote or aborted participant. It persistently records abort and
changes the current phase to decided.

`Announce(coordinator, rm)` requires the running current leader in decided
phase, a running target, and a non-none local coordinator decision. It adds
the announcement carrying the current epoch and decision to `messages`.

`ApplyDecision(rm, decision)` requires a running participant and a matching
announcement to that participant from any epoch. Commit may be applied only
from prepared state; abort may be applied from working or prepared state. The
participant moves persistently to the announced terminal state.

`Crash(actor)` requires a running actor and remaining crash budget. It stops
the actor and increments `crashes`. If the actor is the current leader with no
persistent decision, the current collection phase is reset to collecting and
all volatile reports and observations are cleared. A decided leader retains
its decision and decided phase. All other persistent state is unchanged.

`Recover(actor)` restarts a stopped actor without erasing any persistent state.

`Promote(coordinator)` requires a running nonleader coordinator while the
current leader is down and `epoch < MaxEpoch`. It increments the epoch,
authorizes the new leader, and resets the current phase, reports, and
observations to their initial collecting values. Persistent participant and
coordinator records are unchanged.

`Next` existentially selects one declared action instance. Temporal stuttering
is supplied only by `Spec`.

## Faults and fairness

At most `MaxCrashes` crash actions occur. Use weak fairness for votes,
decisions, announcements, recovery, and decision application. Use strong
fairness for reporting and promotion because their enabledness may be
interrupted by bounded crashes. Crash itself is not fair.

## Properties

`Safety` includes type correctness, vote/state consistency, epoch and leader
discipline, agreement of every non-none coordinator decision, agreement of all
terminal participant states, and the rule that commit is justified only by
persistent yes votes from every participant.

`Liveness` requires every participant eventually to reach committed or aborted
under the finite crash budget and declared fairness.

`StateConstraint` bounds `epoch` and `crashes` by their configured maxima.

## Observable interface

Declare exactly the twelve variables and ten actions listed in the manifest.
Auxiliary variables and helper operators are allowed.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`, defining every
required operator.
