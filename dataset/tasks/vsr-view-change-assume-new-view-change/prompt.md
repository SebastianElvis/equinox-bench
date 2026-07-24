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

Initially, `replicas` contains the positive integers through `ReplicaCount`.
Every replica is `Normal`, has view number and last-normal-view one, operation
and commit numbers zero, an empty log, a zero peer-operation number for every
replica, and false sent-do-view-change and sent-start-view flags. Every replica
can make progress, the progress-change counter and timer-change counter are
zero, and the message bag and acknowledged-command map are empty.

## Communication

Prepare, prepare-acknowledgment, start-view-change, do-view-change, and
start-view records use a lossy duplicating bag network. When a replica sends a
do-view-change report to itself as the new primary, that report is inserted
with pending-delivery count zero and therefore counts as already received.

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

More exactly, `Liveness` applies weak fairness to every action except
`NoProgressChange`: `TimerSendSVC`, both start-view-change receives,
`SendDVC`, both do-view-change receives, `SendSV`, `ReceiveSV`, and the four
normal-operation actions. A continuously enabled instance of each combined
action must eventually occur.

## Properties

`NoLogDivergence`, `AcknowledgedWritesExistOnMajority`, and
`AcknowledgedWriteNotLost` are safety checks. `BlockedOnLastViewChange`,
`AllReplicasMoveToSameView`, `ConvergenceToView`, and
`OpEventuallyAllOrNothing` diagnose view and operation convergence.

Precisely, `NoLogDivergence` forbids two replicas from having different
entries at an index committed by both. `AcknowledgedWritesExistOnMajority`
requires each acknowledged command to occur in a strict majority of replica
logs, while `AcknowledgedWriteNotLost` requires it in at least one.
`TestInv` is the constant true predicate in this pinned variant.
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
  `rep_peer_op_number`, `rep_last_normal_view`, `rep_sent_dvc`, `rep_sent_sv`,
  `no_progress`, `no_progress_ctr`, `aux_svc`, `aux_client_acked`
- Actions: `ReceiveClientRequest`, `ReceivePrepareMsg`, `ReceivePrepareOkMsg`,
  `ExecuteOp`, `TimerSendSVC`, `ReceiveHigherSVC`, `ReceiveMatchingSVC`,
  `SendDVC`, `ReceiveHigherDVC`, `ReceiveMatchingDVC`, `SendSV`, `ReceiveSV`,
  `NoProgressChange`
- Operators: `Init`, `ValidDvc(r, m)`, `HighestLog(r)`, `Next`, `Spec`,
  `LivenessSpec`, `Liveness`, `TestInv`, `NoLogDivergence`,
  `AcknowledgedWritesExistOnMajority`, `AcknowledgedWriteNotLost`,
  `BlockedOnLastViewChange`, `AllReplicasMoveToSameView`,
  `ConvergenceToView`, `OpEventuallyAllOrNothing`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the
higher-view shortcut and delivery-count semantics.

## Source record
Grounded in the pinned
[higher-view assumption analysis model](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.tla).
