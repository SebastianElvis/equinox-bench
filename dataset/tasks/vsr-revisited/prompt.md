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

`replicas` is exactly the positive integer interval ending at
`ReplicaCount`, and `clients` is exactly the positive integer interval ending
at `ClientCount`; both counts are positive integers. View, operation, commit,
last-normal-view, recovery-number, request-number, and message-count data are
natural numbers. `StartViewOnTimerLimit` and `RestartEmptyLimit` are natural
bounds.

The per-replica state has these source-level shapes: `rep_status` maps
replicas to the three status values; `rep_log` maps replicas to sequences of
log-entry records; the view, operation, commit, last-normal-view, and recovery
number variables map replicas to naturals; `rep_peer_op_number` maps each
replica to a replica-to-natural function; and `rep_client_table` maps each
replica and client to a record with natural `request_number`, natural
`op_number`, and Boolean `executed`. `rep_svc_recv`, `rep_dvc_recv`, and
`rep_rec_recv` map replicas to sets of the corresponding message records;
`rep_sent_dvc` and `rep_sent_sv` map replicas to Booleans. `messages` is a
finite bag represented as a function from message records to positive pending
delivery counts. `aux_svc` and `aux_restart` are naturals, and
`aux_client_acked` is a finite partial function from `Values` to Booleans.

Initially, `replicas` contains the positive integers through `ReplicaCount` and
`clients` contains the positive integers through `ClientCount`. Every replica
is `Normal`, has view number one, operation and commit numbers zero, an empty
log, a zero peer-operation number for every replica, last-normal-view zero,
recovery number zero, empty received start-view-change, do-view-change, and
recovery-response sets, and false sent-do-view-change and sent-start-view
flags. Every replica's row for every client has request number zero, operation
number zero, and `executed` true. The message bag and acknowledged-command map
are empty, and both `aux_svc` and `aux_restart` are zero.

## Communication

Prepares, prepare acknowledgments, the three view-change messages, state
transfer messages, and recovery messages travel through a lossy duplicating
bag network. `SendOnce` prevents duplicate insertion of the same record where
required. Although the legacy API declares `RequestMsg`, `ReplyMsg`, and
`CommitMsg`, no action in this pinned model sends or receives those three
message types: client requests are injected directly by
`ReceiveClientRequest`, and client replies are abstracted away.

The status constants `Normal`, `ViewChange`, and `Recovering` are distinct
model values. The twelve message-type constants are another pairwise-distinct
family. `Nil` is a separate sentinel, not a replica, client, command, status,
or message-type value.

Every log-entry record has exactly the fields `view_number` (natural),
`operation` (in `Values`), `client_id` (natural), and `request_number`
(natural). Message records have exactly these fields:

- prepare: `type`, `view_number`, `message` (a log entry), `op_number`,
  `commit_number`, `dest`, and `source`;
- prepare acknowledgment: `type`, `view_number`, `op_number`, `dest`, and
  `source`;
- commit: `type`, `view_number`, `commit_number`, `dest`, and `source`;
- start-view-change: `type`, `view_number`, `dest`, and `source`;
- do-view-change: `type`, `view_number`, `log`, `last_normal_vn`,
  `op_number`, `commit_number`, `dest`, and `source`;
- start-view: `type`, `view_number`, `log`, `op_number`, `commit_number`,
  `dest`, and `source`;
- get-state: `type`, `view_number`, `op_number`, `dest`, and `source`;
- new-state: `type`, `view_number`, `log`, `first_op`, `op_number`,
  `commit_number`, `dest`, and `source`;
- recovery request: `type`, `x`, `dest`, and `source`;
- recovery response: `type`, `view_number`, `x`, `log`, `op_number`,
  `commit_number`, `dest`, and `source`.

All message view, operation, commit, and first-operation numbers, identifiers,
and recovery nonce `x` are naturals. A message `log` is a finite function
from natural indices to log entries; in a recovery response, `log`,
`op_number`, and `commit_number` may instead carry `Nil` when the responder
is not the primary.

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

`Spec` allows stuttering and applies weak fairness to the single combined
`Next` action: if some `Next` step remains continuously enabled, a `Next`
step must eventually occur.

## Properties

`NoLogDivergence`, as written in the pinned source, quantifies operation
indices present in two replica logs but compares the selected entry of the
first replica with itself; preserve that literal (vacuous) source behavior.
`AcknowledgedWritesExistOnMajority` requires every command marked
acknowledged in `aux_client_acked` to occur in the log of a strict majority
of replicas. `AcknowledgedWriteNotLost` requires each such command to remain
in at least one replica log. `AllReplicasMoveToSameView` is a state predicate
requiring every pair of replicas to have equal view numbers and both be
`Normal`; `ViewChangeCompletes` requires that state to recur infinitely
often.

## Observable Interface

Expose constants `ReplicaCount`, `ClientCount`, `Values`,
`StartViewOnTimerLimit`, `RestartEmptyLimit`, `Normal`, `ViewChange`,
`Recovering`, `RequestMsg`, `ReplyMsg`, `PrepareMsg`, `PrepareOkMsg`,
`CommitMsg`, `StartViewChangeMsg`, `DoViewChangeMsg`, `StartViewMsg`,
`GetStateMsg`, `NewStateMsg`, `RecoveryMsg`, `RecoveryResponseMsg`, and
`Nil`.

Expose variables `replicas`, `rep_status`, `rep_log`, `rep_view_number`,
`rep_op_number`, `rep_commit_number`, `rep_peer_op_number`,
`rep_client_table`, `rep_last_normal_view`, `rep_svc_recv`, `rep_dvc_recv`,
`rep_sent_dvc`, `rep_sent_sv`, `rep_rec_number`, `rep_rec_recv`, `clients`,
`messages`, `aux_svc`, `aux_restart`, and `aux_client_acked`; and
actions/operators `Init`, `Primary(v)`, `IsPrimary(r)`,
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

## Source record
Grounded in the pinned
[full replication and recovery specification](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/VSR.tla).
