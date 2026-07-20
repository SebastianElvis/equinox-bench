# Natural-language formalization task

## Model

Model `ReplicaCount` crash-recovery replicas and `ClientCount` clients
replicating commands from `Values`. Views select a deterministic primary.
Replicas are `Normal`, in `ViewChange`, or `Recovering`. The finite model
bounds timer-started view changes and empty restarts.

## State

`replicas` and `clients` are the active identifier sets; `messages` is a bag
of pending deliveries. Per replica maintain status, log, view, operation and
commit numbers, peer operation numbers, client table, last normal view,
received start/do-view-change messages, sent flags, and recovery nonce and
responses. `aux_svc`, `aux_restart`, and `aux_client_acked` bound exploration
and retain acknowledged-write history.

## Communication

Requests, replies, prepares, prepare acknowledgments, commits, three
view-change messages, state transfer messages, and recovery messages travel
through a lossy duplicating bag network. `SendOnce` prevents duplicate
insertion of the same record where required.

## Transitions

The normal path accepts a client request only at the current primary, appends
one numbered log entry, broadcasts prepare, collects a majority of matching
prepare acknowledgments, advances commit, executes in order, and replies
idempotently through the client table. Lagging replicas request state and
install a safe transferred log/commit prefix.

A timer starts a higher view and broadcasts start-view-change. Higher-view
messages move receivers into that view. After a majority, each replica sends
one do-view-change report to the new primary. The primary selects the report
with highest last-normal view and operation number, adopts its log and the
maximum safe commit number, then broadcasts start-view. Recipients install
that state and resume normal operation.

`RestartEmpty` erases volatile replica state and enters recovery.
`ReceivesRecoveryMsg`, `ReceivesRecoveryResponseMsg`, and `CompleteRecovery`
use a fresh recovery number and a quorum including the current primary to
install current state. `Next` schedules every client, protocol, state
transfer, view-change, recovery, duplicate, and drop action.

## Faults

Replicas may restart empty; the network may lose, delay, reorder, and
duplicate messages. There are no Byzantine faults.

## Fairness

`Spec` allows stuttering and requires weak fairness of the combined `Next`.

## Properties

`NoLogDivergence` compares committed prefixes. `AcknowledgedWritesExistOnMajority`
and `AcknowledgedWriteNotLost` protect replied-to commands. Liveness formulas
`AllReplicasMoveToSameView` and `ViewChangeCompletes` describe convergence
under their antecedents.

## Observable Interface

Expose constants `ReplicaCount`, `ClientCount`, `Values`,
`StartViewOnTimerLimit`, `RestartEmptyLimit`, `Normal`, `ViewChange`,
`Recovering`, all twelve message-type constants, and `Nil`; all variables
listed in State; and actions/operators `Init`, `Primary(v)`, `IsPrimary(r)`,
`ReceiveClientRequest`, `ReceivePrepareMsg`, `ReceivePrepareOkMsg`,
`ExecuteOp`, `SendGetState`, `ReceiveGetState`, `ReceiveNewState`,
`TimerSendSVC`, `ReceiveHigherSVC`, `ReceiveMatchingSVC`, `SendDVC`,
`ReceiveHigherDVC`, `ReceiveMatchingDVC`, `HighestLog(r)`, `SendSV`,
`ReceiveSV`, `RestartEmpty`, `ReceivesRecoveryMsg`,
`ReceivesRecoveryResponseMsg`, `CompleteRecovery`, `Next`, `Spec`,
`NoLogDivergence`, `AcknowledgedWritesExistOnMajority`,
`AcknowledgedWriteNotLost`, `AllReplicasMoveToSameView`,
`ViewChangeCompletes`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, preserving message
records, recovery nonces, and view-change selection rules.

## Provenance

Grounded in the pinned
[full replication and recovery specification](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/VSR.tla).
