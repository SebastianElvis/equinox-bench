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

`ReplicaCount` is a positive integer and `replicas` contains exactly the
integers from one through `ReplicaCount`, inclusive. `StartViewOnTimerLimit` and
`NoProgressChangeLimit` are natural bounds. View, operation, commit, last
normal view, progress-count, timer-count, identifier, and message
multiplicity data are natural numbers. `rep_status` maps replicas to the two
status values; `rep_log` maps replicas to sequences of log entries;
`rep_view_number`, `rep_op_number`, `rep_commit_number`, and
`rep_last_normal_view` map replicas to naturals; `rep_peer_op_number` maps
each replica to a replica-to-natural function; the sent flags and
`no_progress` map replicas to Booleans; `messages` is a finite function from
message records to positive pending-delivery counts; and
`aux_client_acked` is a finite partial function from `Values` to Booleans.
For every replica, `rep_recv_dvc` is a set whose elements are exactly
do-view-change message records.

Initially, `replicas` contains the positive integers through `ReplicaCount`.
Every replica is `Normal`, has view number and last-normal-view one, operation
and commit numbers zero, an empty log, a zero peer-operation number for every
replica, false sent-start-view-change, sent-do-view-change, and sent-start-view
flags, and an empty received-do-view-change set. Every replica can make
progress, the progress-change counter and timer-change counter are zero, and
the message bag and acknowledged-command map are empty.

## Communication

Prepare, prepare acknowledgment, start-view-change, do-view-change, and
start-view records travel through a bag network permitting loss,
reordering, and duplication. Re-sends increment delivery multiplicity rather
than atomically replacing all evidence.

`Normal` and `ViewChange` are distinct status model values. The five
message-type constants are pairwise distinct model values, and `Nil` is a
separate sentinel outside the replica, command, status, and message-type
domains.

A reachable log entry has exactly `view_number` (natural), `operation` (in
`Values`), and `client_id` (natural). The source also declares an unused
`LogEntryType` helper with a natural `request_number` field, but no action in
this pinned variant constructs that fourth field. The exact reachable message
record fields are:

- prepare: `type`, `view_number`, `message` (a log entry), `op_number`,
  `commit_number`, `dest`, and `source`;
- prepare acknowledgment: `type`, `view_number`, `op_number`, `dest`, and
  `source`;
- start-view-change: `type`, `view_number`, `dest`, and `source`;
- do-view-change: `type`, `view_number`, `log`, `last_normal_vn`,
  `op_number`, `commit_number`, `dest`, and `source`;
- start-view: `type`, `view_number`, `log`, `op_number`, `commit_number`,
  `dest`, and `source`.

All record numbers and identifiers are naturals, and each message `log` is a
finite function from natural indices to log entries.

## Transitions

During normal operation, the primary appends a numbered command and sends
prepare; replicas accept only the next consistent operation, acknowledge,
and execute after majority commitment.

Timer and higher-view messages move replicas to view change. A timer may start
a new round only before start-view-change has been sent or after
do-view-change has been sent. Start-view-change is sent separately;
`ResendSVC` sends another start-view-change to a peer only when the sender has
no pending copy to that peer and has never observed the corresponding
start-view-change from that peer. Start-view itself is not re-sent.

A replica sends do-view-change after sufficient evidence. On receipt, its
per-replica tracker first discards reports below the supplied tracking view and
any existing report from the same source, then adds the new report. A
higher-view do-view-change advances the receiver by exactly one view rather
than jumping to the message's view. A tracked report is valid when its view is
at least the receiver's current view. Given a majority of valid reports,
`SendSV` independently chooses the greatest valid view number, the log with
greatest last-normal-view and then operation number, and the greatest commit
number; these choices need not come from the same report. It installs those
three results, sends one start-view, and clears the tracker.
`NoProgressChange` controls schedulable replicas. `Next` includes all normal,
view-change, network, and progress actions.

## Faults

The network may drop, duplicate, delay, and reorder messages. There are no
replica restarts or Byzantine faults in this reduced analysis task.

## Fairness

`Spec` has stuttering but no fairness. `LivenessSpec` additionally includes
the explicit `Liveness` assumptions and weak-fair progress conditions.

More exactly, `Liveness` applies weak fairness to every action except
`NoProgressChange`: `TimerSendSVC`, both start-view-change receives,
`ResendSVC`, `SendDVC`, both do-view-change receives, `SendSV`, `ReceiveSV`,
and the four normal-operation actions. A continuously enabled instance of
each combined action must eventually occur.

## Properties

Require `NoLogDivergence`, majority survival of acknowledged commands, and no
acknowledged-write loss. `TestInv` is the constant true predicate in this
pinned variant. The liveness suite checks eventual view convergence and
all-or-nothing propagation of an operation despite incremental re-sends.

Precisely, `NoLogDivergence` forbids two replicas from having different
entries at an index committed by both. `AcknowledgedWritesExistOnMajority`
requires each acknowledged command to occur in a strict majority of replica
logs, while `AcknowledgedWriteNotLost` requires it in at least one.
`NoReplicaMoreThanOneViewAheadOfMajority` forbids a replica whose view exceeds
every member of some strict-majority set by more than one.
`BlockedOnLastViewChange` recognizes exhaustion of timer-driven changes when
a paused replica is the primary selected by a strict majority's current
views. Unless that exception holds, `AllReplicasMoveToSameView` requires all
unpaused replicas to be `Normal` in one view. `ConvergenceToView` requires
that predicate to recur infinitely often. `OpEventuallyAllOrNothing`
requires every command recorded in `aux_client_acked` eventually either to
appear at all unpaused replicas or at none of them, with the blocked exception
treated as paused.

## Observable Interface

Expose exactly:

- Constants: `ReplicaCount`, `Values`, `StartViewOnTimerLimit`,
  `NoProgressChangeLimit`, `Normal`, `ViewChange`, `PrepareMsg`,
  `PrepareOkMsg`, `StartViewChangeMsg`, `DoViewChangeMsg`, `StartViewMsg`,
  `Nil`
- Variables: `replicas`, `messages`, `rep_status`, `rep_log`,
  `rep_view_number`, `rep_op_number`, `rep_commit_number`,
  `rep_peer_op_number`, `rep_last_normal_view`, `rep_sent_svc`, `rep_sent_dvc`,
  `rep_sent_sv`, `rep_recv_dvc`, `no_progress`, `no_progress_ctr`, `aux_svc`,
  `aux_client_acked`
- Actions: `ReceiveClientRequest`, `ReceivePrepareMsg`, `ReceivePrepareOkMsg`,
  `ExecuteOp`, `TimerSendSVC`, `ReceiveHigherSVC`, `ReceiveMatchingSVC`,
  `ResendSVC`, `SendDVC`, `ReceiveHigherDVC`, `ReceiveMatchingDVC`, `SendSV`,
  `ReceiveSV`, `NoProgressChange`
- Operators: `Init`, `ValidDvc(r, m)`, `HighestLog(r)`, `Next`, `Spec`,
  `LivenessSpec`, `Liveness`, `NoLogDivergence`,
  `AcknowledgedWritesExistOnMajority`, `AcknowledgedWriteNotLost`,
  `NoReplicaMoreThanOneViewAheadOfMajority`, `TestInv`,
  `BlockedOnLastViewChange`, `AllReplicasMoveToSameView`,
  `ConvergenceToView`, `OpEventuallyAllOrNothing`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve
incremental re-send counts and per-view do-view-change accumulation.

## Source record
Grounded in the pinned
[incremental re-send analysis model](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_INC_RESEND.tla).
