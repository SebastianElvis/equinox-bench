# Natural-language formalization task

## Model

Model a fixed integer-indexed replica group and commands `Values`. Each view
has a deterministic primary. Replicas are `Normal` or in `ViewChange`.
`StartViewOnTimerLimit` bounds timer changes and `NoProgressChangeLimit`
bounds explicit liveness pauses.

## State

Maintain `replicas`, bag `messages`, and per-replica status, log, view,
operation number, commit number, peer operation numbers, last normal view,
and flags for sent do-view-change and start-view messages. Received
view-change evidence remains in the message bag rather than in separate
receive-set variables. `no_progress` and its counter control which replicas
can step; auxiliary variables track timer changes and acknowledged commands.

## Communication

Prepare, prepare-acknowledgment, start-view-change, do-view-change, and
start-view records use a lossy duplicating bag network. This variant may
re-send a message while treating the new copy as already received, matching
its delivery-count abstraction.

## Transitions

Normal execution appends at the primary, broadcasts prepare, records peer
acknowledgments, commits after a majority, and executes operations in order.
A timer or higher-view evidence enters view change. A majority of
start-view-change messages enables one do-view-change report to the new
primary. The new primary chooses the valid report with the highest last
normal view and then largest operation number, installs its log and safe
commit number, and sends start-view. Recipients install the selected log and
resume normal state.

The distinguishing assumption of this task is that when a replica receives a
higher do-view-change message, it may directly begin the new view-change
round without requiring a separate newly received start-view-change
notification. `NoProgressChange` independently toggles scheduling progress.

## Faults

Messages may be delayed, duplicated, or dropped. Replicas do not restart in
this reduced model and are not Byzantine.

## Fairness

`Spec` has no fairness. `LivenessSpec` adds the source model's explicit
`Liveness` formula, which combines weak-fair progress constraints and
assumptions encoded by `no_progress`.

## Properties

`NoLogDivergence`, `AcknowledgedWritesExistOnMajority`, and
`AcknowledgedWriteNotLost` are safety checks. `BlockedOnLastViewChange`,
`AllReplicasMoveToSameView`, `ConvergenceToView`, and
`OpEventuallyAllOrNothing` diagnose view and operation convergence.

## Observable Interface

Expose constants `ReplicaCount`, `Values`, `StartViewOnTimerLimit`,
`NoProgressChangeLimit`, `Normal`, `ViewChange`, `PrepareMsg`,
`PrepareOkMsg`, `StartViewChangeMsg`, `DoViewChangeMsg`, `StartViewMsg`,
`Nil`; variables `replicas`, `messages`, `rep_status`, `rep_log`,
`rep_view_number`, `rep_op_number`, `rep_commit_number`,
`rep_peer_op_number`, `rep_last_normal_view`, `rep_sent_dvc`, `rep_sent_sv`,
`no_progress`, `no_progress_ctr`, `aux_svc`, `aux_client_acked`; and the
source actions `Init`, `ReceiveClientRequest`,
`ReceivePrepareMsg`, `ReceivePrepareOkMsg`, `ExecuteOp`, `TimerSendSVC`,
`ReceiveHigherSVC`, `ReceiveMatchingSVC`, `SendDVC`, `ReceiveHigherDVC`,
`ReceiveMatchingDVC`, `ValidDvc(r,m)`, `HighestLog(r)`, `SendSV`,
`ReceiveSV`, `NoProgressChange`, `Next`, `Spec`, `LivenessSpec`, `Liveness`
and the properties named above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the
higher-view shortcut and delivery-count semantics.

## Provenance

Grounded in the pinned
[higher-view assumption analysis model](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.tla).
