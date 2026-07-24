# Natural-language formalization task

## Model

Model a bounded universe `Server`, with an initial cluster of size
`InitClusterSize`, replicating `Value`s. Membership changes are individual
`AddServerCommand` and `RemoveServerCommand` entries. `IncludeThesisBug`
selects whether the known unsafe admission rule is retained.

## State

Maintain message bag, acknowledged values and exploration counters; per
server maintain active `config`, term, role (including `NotMember`), vote,
log, commit index, votes, next/match indices, and pending response. A server
can also be reset with the same identity and blank state.

## Communication

Vote, append, and snapshot request/response messages may be lost or
duplicated. Snapshots transfer committed log/configuration state to a blank
or lagging server.

## Transitions

Normal election and log replication follow term/quorum rules under the
server's current configuration. A leader may append at most one pending
membership command. `AppendAddServerCommandToLog(i)` expands configuration;
`AppendRemoveServerCommandToLog(i)` removes one member. Configuration takes
effect when its entry is observed in the log and may roll back if that entry
is truncated. Commitment uses the configuration applicable to the entry.
`SendSnapshot` and handlers install state on a member that cannot be repaired
with ordinary append. `ResetWithSameIdentity(i)` is allowed only by the
source guard `IsSafeToWipe(i)`; toggling the thesis-bug rule exercises the
documented split-brain history.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Bounded restarts, message loss/duplication, and blank-state same-identity
resets are modeled. No Byzantine faults occur.

## Fairness

`Spec` has no fairness. `LivenessSpec` forbids stuttering.

## Properties

`ReconfigurationCompletes`, `MaxOneReconfigurationAtATime`,
`NoLogDivergence`, acknowledged-value preservation, and
`CommittedEntriesReachMajority` are required diagnostics.

## Observable Interface

Expose every source constant and variable, including `config`,
`addReconfigCtr`, and `removeReconfigCtr`. Require `Init`, `Restart(i)`,
`IsSafeToWipe(i)`, `ResetWithSameIdentity(i)`, election/client/append/commit
actions, `AppendAddServerCommandToLog(i)`,
`AppendRemoveServerCommandToLog(i)`, `SendSnapshot(i,j)`, snapshot and
protocol handlers, duplicate/drop actions, `Next`, `Spec`, `LivenessSpec`,
and all Properties operators.

The candidate semantic entry points are `Init`, `Next`; these names are exact.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, preserving
same-identity reset and immediate log-derived membership.

## Source record
Grounded in the pinned [add/remove reconfiguration model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/standard-raft/RaftWithReconfigAddRemove.tla)
and its [documented counterexample](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/standard-raft/README.md).
