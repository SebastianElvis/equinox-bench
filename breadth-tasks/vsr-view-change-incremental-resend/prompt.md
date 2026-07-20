# Natural-language formalization task

## Model

Model a fixed replica group replicating `Values` across numbered views with a
deterministic primary. Replicas are `Normal` or in `ViewChange`. Finite
constants bound timer-triggered view changes and changes to replica progress.

## State

Maintain replica set `replicas`, message bag `messages`, and functions
`rep_status`, `rep_log`, `rep_view_number`, `rep_op_number`,
`rep_commit_number`, `rep_peer_op_number`, and `rep_last_normal_view`.
View-change bookkeeping consists of `rep_sent_svc`, `rep_sent_dvc`,
`rep_sent_sv`, and the set-valued `rep_recv_dvc`. `no_progress`,
`no_progress_ctr`, `aux_svc`, and `aux_client_acked` control liveness and
retain acknowledged-write history.

## Communication

Prepare, prepare acknowledgment, start-view-change, do-view-change, and
start-view records travel through a bag network permitting loss,
reordering, and duplication. Re-sends increment delivery multiplicity rather
than atomically replacing all evidence.

## Transitions

During normal operation, the primary appends a numbered command and sends
prepare; replicas accept only the next consistent operation, acknowledge,
and execute after majority commitment.

Timer and higher-view messages move replicas to view change.
Start-view-change is sent separately and may be re-sent incrementally.
A replica sends do-view-change after sufficient evidence. The new primary
accumulates valid reports even when reports for several view numbers arrive
interleaved. For its current view it selects the report with highest
last-normal view and operation number, adopts that log and the maximum safe
commit point, and incrementally re-sends start-view until recipients install
it. `NoProgressChange` controls schedulable replicas. `Next` includes all
normal, view-change, network, and progress actions.

## Faults

The network may drop, duplicate, delay, and reorder messages. There are no
replica restarts or Byzantine faults in this reduced analysis task.

## Fairness

`Spec` has stuttering but no fairness. `LivenessSpec` additionally includes
the explicit `Liveness` assumptions and weak-fair progress conditions.

## Properties

Require `NoLogDivergence`, majority survival of acknowledged commands, and no
acknowledged-write loss. `TestInv` combines the view-change safety checks.
The liveness suite checks eventual view convergence and all-or-nothing
propagation of an operation despite incremental re-sends.

## Observable Interface

Expose constants `ReplicaCount`, `Values`, `StartViewOnTimerLimit`,
`NoProgressChangeLimit`, `Normal`, `ViewChange`, `PrepareMsg`,
`PrepareOkMsg`, `StartViewChangeMsg`, `DoViewChangeMsg`, `StartViewMsg`,
`Nil`; every variable listed in State; and `Init`, `ReceiveClientRequest`,
`ReceivePrepareMsg`, `ReceivePrepareOkMsg`, `ExecuteOp`, `TimerSendSVC`,
`ReceiveHigherSVC`, `ReceiveMatchingSVC`, `ResendSVC`, `SendDVC`, `ReceiveHigherDVC`,
`ReceiveMatchingDVC`, `ValidDvc(r,m)`, `HighestLog(r)`, `SendSV`,
`ReceiveSV`, `NoProgressChange`, `Next`, `Spec`, `LivenessSpec`, `Liveness`,
`NoLogDivergence`, `AcknowledgedWritesExistOnMajority`,
`AcknowledgedWriteNotLost`, and `TestInv`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve
incremental re-send counts and per-view do-view-change accumulation.

## Provenance

Grounded in the pinned
[incremental re-send analysis model](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_INC_RESEND.tla).
