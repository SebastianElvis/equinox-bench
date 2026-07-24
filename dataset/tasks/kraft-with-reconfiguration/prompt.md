# Natural-language formalization task

## Model

Model hosts with composite host/disk identities, voter and observer roles,
follower-pull replication, and one-at-a-time add/remove reconfiguration.
Initial/minimum/maximum cluster sizes and fault/election/change counts are
bounded by source constants.

## State

Expose `servers`, message bag, derived `config`, epoch, role, state, vote,
leader, pending fetch, log, high watermark, votes, follower end offsets,
acknowledgments, and all source exploration/identity counters.

## Communication

Vote, begin-quorum, fetch, join, and remove request/response messages are
unreliable. Fetch responses reject, report divergence, or return suffixes.

## Transitions

Servers restart with state or lose state and receive a fresh disk identity.
Voters elect leaders; followers/observers pull and repair logs. A new observer
catches up, sends a join request, and becomes voter once the add command
appears in its log. Remove requests append one remove command. Membership is
immediate from the latest log configuration and can revert after truncation.
A removed leader remains observer-leader to commit its removal before
resigning; stale voters may continue fetching until they observe removal.

## Faults

State loss, restart, loss/duplication, and membership churn occur. Composite
identity prevents old-incarnation impersonation.

## Fairness

`Spec` has no fairness; `LivenessSpec` adds `NoStuttering`.

## Properties

Require `ReconfigurationNotStuck`, `NoIllegalState`, `StatesMatchRoles`,
`NeverTwoLeadersInSameEpoch`, `NoLogDivergence`, acknowledged-value
preservation, and source all-or-nothing configuration/value properties.

## Observable Interface

Expose every source constant/variable. Require all named election, begin
quorum, fetch, high-watermark, restart, start-server, join and remove actions;
specifically `RestartWithState`, `RestartWithoutState`, `RequestVote`,
`BecomeLeader`, `StartNewServer`, `SendJoinRequest`, `AcceptJoinRequest`,
`RejectJoinRequest`, `HandleRejectJoinResponse`, `HandleRemoveRequest`,
`Next`, `Spec`, `LivenessSpec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla`, preserving composite identities and
log-derived role changes.

## Source record
Grounded in the pinned [reconfigurable pull model](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/pull-raft/KRaftWithReconfig.tla).
