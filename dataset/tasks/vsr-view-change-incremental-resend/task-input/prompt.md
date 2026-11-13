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
message records to natural pending-delivery counts; and
`V1` is a finite partial function from `Values` to Booleans.
For every replica, `V11` is a set whose elements are exactly
do-view-change message records.

`V15` holds the status of each replica. `V8` holds the log of each replica.
`V16` holds the current view number of each replica. `V9` holds the
operation number of each replica. `V6` holds the commit number of each
replica. `V7` holds the last normal view of each replica. `V10` maps each
replica to the operation number that each peer acknowledged to it.
`V14`, `V12`, and `V13` are the sent-start-view-change,
sent-do-view-change, and sent-start-view flags, in that order. Each flag
is TRUE when the replica sent that message kind for its current view.
`V11` holds the do-view-change records that each replica received. `V4`
maps each replica to TRUE when that replica is paused. `V4` maps each
replica to FALSE when that replica can make progress. `V5` is the
progress-change counter, as one natural number. `V5` counts the `A7`
steps. `V2` is the timer-change counter, as one natural number. `V2`
counts the timer-triggered start-view-change steps. `V1` maps each command
that a primary accepted to a Boolean. The primary adds the entry with the
value FALSE when it appends the command to its log. A primary changes the
entry to TRUE when it executes that operation.

Initially, `V17` contains the positive integers through `ReplicaCount`.
Every replica is `Normal`, has view number and last-normal-view one, operation
and commit numbers zero, an empty log, a zero peer-operation number for every
replica, false sent-start-view-change, sent-do-view-change, and sent-start-view
flags, and an empty received-do-view-change set. Every `V4` entry is
FALSE, so every replica can make progress. The progress-change counter and timer-change counter are zero, and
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
`Values`), and `client_id` equal to `Nil`. The source also declares an unused
`O18` record-set helper with natural `client_id` and `request_number` fields,
but no action in this pinned variant constructs records from that set. The exact reachable message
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
no matching message whose count is exactly one and has never observed the
corresponding start-view-change from that peer. Start-view itself is not
re-sent.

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

`O40(r)` and `O17(r)` return the current and last normal views. `O29(v)`
selects replica `1 + ((v - 1) % ReplicaCount)`. `O16(r)` tests whether `r` is
that primary. `O6(r)` tests that `r` is not paused. `O19(a, b)` returns the
smaller value. `O20` constructs a start-view-change record. `O38` updates the
do-view-change tracker as described above. `O39` tests whether a tracked
report has at least the current view.

`O32` sends one message with count one. `O33` records a locally received
message with count zero. `A21` sends only when the message is absent. `O34`,
`O5`, and `O9` are the pure send, broadcast, and decrement functions. `O4`
broadcasts. `O8` decrements one message. `A2` decrements and broadcasts. `A3`
decrements and sends. `A8` tests message type, destination, and positive
count. `O27`, `O28`, `O35`, `O10`, and `O36` are the five message record sets
listed above.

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

`O11`, `O12`, `O13`, and `O14` select the greatest commit number, best log,
its length, and greatest view from valid tracked reports. `O15` tests majority
acknowledgment for one operation number. `O25` and `O26` are the paused-or-no-
operation and paused-or-has-operation predicates. `O30` is the diagnostic
same-view predicate for tracked reports. `O31` tests whether a replica log
contains a value.

`O43` is the replica-state tuple `<<V15, V8, V16, V9, V10, V6, V7>>`. `O44`
is the view-change tuple `<<V14, V12, V13, V11>>`. `O41` is the auxiliary
tuple `<<V2, V1>>`. `O42` is the progress-control tuple `<<V4, V5>>`. `O46`
is the tuple `<<O43, O44, O42, V17, V3>>`.
`O45` is the set of all permutations of `Values`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `DoViewChangeMsg`, `Nil`, `NoProgressChangeLimit`, `Normal`, `PrepareMsg`, `PrepareOkMsg`, `ReplicaCount`, `StartViewChangeMsg`, `StartViewMsg`, `StartViewOnTimerLimit`, `Values`, `ViewChange`
- Variables: `V1`, `V10`, `V11`, `V12`, `V13`, `V14`, `V15`, `V16`, `V17`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10`, `A11`, `A12`, `A13`, `A14`, `A15`, `A16`, `A17(r, peer)`, `A18`, `A19(r)`, `A2(d, msg, source)`, `A20`, `A21(m)`, `A22`, `A23`, `A3(d, m)`, `A4`, `A5`, `A6`, `A7`, `A8(m, type, r)`, `A9`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11(r)`, `O12(r)`, `O13(r)`, `O14(r)`, `O15(r, op_number)`, `O16(r)`, `O17(r)`, `O18`, `O19(a, b)`, `O2`, `O20(r, dest, view_number)`, `O21`, `O22`, `O23(r)`, `O24`, `O25(r, v)`, `O26(r, v)`, `O27`, `O28`, `O29(v)`, `O3`, `O30`, `O31(r, v)`, `O32(m)`, `O33(m)`, `O34(m, msgs, deliver_count)`, `O35`, `O36`, `O37`, `O38(r, m, view_number)`, `O39(r, m)`, `O4(msg, source)`, `O40(r)`, `O41`, `O42`, `O43`, `O44`, `O45`, `O46`, `O5(msg, source, msgs, reps)`, `O6(r)`, `O7`, `O8(d)`, `O9(m, msgs)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
