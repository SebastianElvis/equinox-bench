# Natural-language formalization task

## Model

Model a fixed replica group replicating `Values` across numbered views with a
deterministic primary. Replicas are `Normal` or in `ViewChange`. Finite
constants bound timer-triggered view changes and changes to replica progress.

## State

Maintain replica set `V17`, message bag `V3`, and functions
`V15`, `V8`, `V16`, `V9`,
`V6`, `V10`, and `V7`.
View-change bookkeeping consists of `V14`, `V12`,
`V13`, and the set-valued `V11`. `V4`,
`V5`, `V2`, and `V1` control liveness and
retain acknowledged-write history.

`ReplicaCount` is a positive integer and `V17` contains exactly the
integers from one through `ReplicaCount`, inclusive. `StartViewOnTimerLimit` and
`NoProgressChangeLimit` are natural bounds. View, operation, commit, last
normal view, progress-count, timer-count, identifier, and message
multiplicity data are natural numbers. `V15` maps replicas to the two
status values; `V8` maps replicas to sequences of log entries;
`V16`, `V9`, `V6`, and
`V7` map replicas to naturals; `V10` maps
each replica to a replica-to-natural function; the sent flags and
`V4` map replicas to Booleans; `V3` is a finite function from
message records to positive pending-delivery counts; and
`V1` is a finite partial function from `Values` to Booleans.
For every replica, `V11` is a set whose elements are exactly
do-view-change message records.

Initially, `V17` contains the positive integers through `ReplicaCount`.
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
`O18` helper with a natural `request_number` field, but no action in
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
`A18` sends another start-view-change to a peer only when the sender has
no pending copy to that peer and has never observed the corresponding
start-view-change from that peer. Start-view itself is not re-sent.

A replica sends do-view-change after sufficient evidence. On receipt, its
per-replica tracker first discards reports below the supplied tracking view and
any existing report from the same source, then adds the new report. A
higher-view do-view-change advances the receiver by exactly one view rather
than jumping to the message's view. A tracked report is valid when its view is
at least the receiver's current view. Given a majority of valid reports,
`A22` independently chooses the greatest valid view number, the log with
greatest last-normal-view and then operation number, and the greatest commit
number; these choices need not come from the same report. It installs those
three results, sends one start-view, and clears the tracker.
`A7` controls schedulable replicas. `Next` includes all normal,
view-change, network, and progress actions.

## Faults

The network may drop, duplicate, delay, and reorder messages. There are no
replica restarts or Byzantine faults in this reduced analysis task.

## Fairness

`Spec` has stuttering but no fairness. `A6` additionally includes
the explicit `A5` assumptions and weak-fair progress conditions.

More exactly, `A5` applies weak fairness to every action except
`A7`: `A23`, both start-view-change receives,
`A18`, `A20`, both do-view-change receives, `A22`, `A16`,
and the four normal-operation actions. A continuously enabled instance of
each combined action must eventually occur.

## Properties

Require `O21`, majority survival of acknowledged commands, and no
acknowledged-write loss. `O37` is the constant true predicate in this
pinned variant. The liveness suite checks eventual view convergence and
all-or-nothing propagation of an operation despite incremental re-sends.

Precisely, `O21` forbids two replicas from having different
entries at an index committed by both. `O2`
requires each acknowledged command to occur in a strict majority of replica
logs, while `O1` requires it in at least one.
`O22` forbids a replica whose view exceeds
every member of some strict-majority set by more than one.
`A1` recognizes exhaustion of timer-driven changes when
a paused replica is the primary selected by a strict majority's current
views. Unless that exception holds, `O3` requires all
unpaused replicas to be `Normal` in one view. `O7` requires
that predicate to recur infinitely often. `O24`
requires every command recorded in `V1` eventually either to
appear at all unpaused replicas or at none of them, with the blocked exception
treated as paused.

## Observable Interface

Expose exactly:

- Constants: `ReplicaCount`, `Values`, `StartViewOnTimerLimit`,
  `NoProgressChangeLimit`, `Normal`, `ViewChange`, `PrepareMsg`,
  `PrepareOkMsg`, `StartViewChangeMsg`, `DoViewChangeMsg`, `StartViewMsg`,
  `Nil`
- Variables: `V17`, `V3`, `V15`, `V8`,
  `V16`, `V9`, `V6`,
  `V10`, `V7`, `V14`, `V12`,
  `V13`, `V11`, `V4`, `V5`, `V2`,
  `V1`
- Actions: `A9`, `A14`, `A15`,
  `A4`, `A23`, `A11`, `A13`,
  `A18`, `A20`, `A10`, `A12`, `A22`,
  `A16`, `A7`
- Operators: `Init`, `O39(r, m)`, `O12(r)`, `Next`, `Spec`,
  `A6`, `A5`, `O21`,
  `O2`, `O1`,
  `O22`, `O37`,
  `A1`, `O3`,
  `O7`, `O24`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve
incremental re-send counts and per-view do-view-change accumulation.
