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
records whether the replica sent that message kind. The Transitions section
states exactly which steps set and clear each flag.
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

Every replica step below requires that the acting replica `r` can make
progress, so `V4[r]` is FALSE. A step that receives a message `m` requires
that `m` is addressed to `r`, has the stated type, and has a positive count
in `V3`. Receiving `m` decrements its count by one. A message with count zero
stays in the domain of `V3`. A broadcast goes to every replica except the
sender. The primary of a view `v` is `O29(v)`.

During normal operation, the primary appends a numbered command and sends
prepare. Replicas accept only the next consistent operation, acknowledge, and
the primary executes after commitment.

- `A9`: a replica `r` that is the primary of its current view and has status
  `Normal` accepts a command `v` that is not yet in the domain of `V1`. It
  appends the entry `[view_number |-> V16[r], operation |-> v, client_id |->
  Nil]` to its log and sets `V9[r]` to the new log length. It broadcasts a
  prepare with that entry, that operation number, its commit number, and its
  current view. It adds `v` to `V1` with the value FALSE.
- `A14`: a replica in status `Normal` receives a prepare whose view equals its
  current view and whose operation number is one more than its `V9` value. It
  appends the prepared entry to its log, sets `V9` to the operation number,
  and sets `V6` to the commit number in the prepare. In the same step, it
  sends an acknowledgment with its current view and that operation number to
  the prepare's source.
- `A15`: the `Normal` primary of its current view receives an acknowledgment
  whose view equals its current view. The operation number of the
  acknowledgment must be one more than the value that `V10` records for that
  source. The step sets that `V10` value to the operation number.
- `A4`: the `Normal` primary of its current view executes the next operation
  when its commit number is below its operation number. The operation number
  `n` is its commit number plus one. The step requires that at least
  `ReplicaCount div 2` replicas `p` have `V10[r][p]` at or above `n`. The
  primary sends no prepare to itself, so with three replicas one peer
  acknowledgment is enough. The step sets the commit number to `n` and sets
  the `V1` entry of the command at log position `n` to TRUE. It sends no
  message.

Timer and higher-view messages move replicas to view change.

- `A23`: it is enabled only while `V2` is below `StartViewOnTimerLimit`. It
  applies only to a replica that is not the primary of its current view. A
  timer may start a new round only before start-view-change has been sent or
  after do-view-change has been sent. So `V14` must be FALSE, or both `V14`
  and `V12` must be TRUE. The step advances the replica's view by one, sets
  its status to `ViewChange`, sets `V14` to TRUE, and sets `V12` and `V13` to
  FALSE. It increases `V2` by one. In the same step, it broadcasts a
  start-view-change for the new view.
- `A11` receives a start-view-change, and `A10` receives a do-view-change.
  Each requires that the message view is greater than the receiver's view.
  Each has no status guard. Each consumes the message, advances the
  receiver's view by exactly one, sets its status to `ViewChange`, sets `V14`
  to TRUE, and sets `V12` and `V13` to FALSE. In the same step, each
  broadcasts a start-view-change for the new view. `A10` also updates the
  receiver's tracker with the received message for the new view. `A11` does
  not change `V11`.
- `A13` is enabled only when the receiver has status `ViewChange` and the
  message view equals the receiver's view. It only decrements that message's
  count.
- `A18` resends a start-view-change for the sender's current view to one
  other peer. It requires that `V14` is TRUE for the sender. It has no status
  guard. The sender must have no start-view-change to that peer for its
  current view whose count is exactly one. `A18` is also blocked when any
  start-view-change from that peer to the sender for the sender's current
  view exists in `V3` with any count, delivered or pending. Start-view itself
  is not re-sent.

A replica sends do-view-change after sufficient evidence.

- `A20` is enabled for a replica with status `ViewChange` and `V12` FALSE. At
  least `ReplicaCount div 2` distinct start-view-change records addressed to
  it for its current view must have count zero in `V3`. The step sets `V12`
  to TRUE. It sends a do-view-change with its current view, log, last normal
  view, operation number, and commit number to the primary of its current
  view. When the sender is not that primary, the message gets count one, and
  `V11` does not change. When the sender is that primary, the step records
  the message in `V3` with count zero. In the same step, it adds the message
  to the sender's `V11` through the tracker update for its current view.
- `A12` receives a do-view-change whose view equals the receiver's view. It
  has no status guard. It updates the receiver's tracker with the message for
  the receiver's view and consumes the message.

On receipt, a per-replica tracker update first discards reports below the
supplied tracking view and any existing report from the same source, then
adds the new report. A higher-view do-view-change advances the receiver by
exactly one view rather than jumping to the message's view. A tracked report
is valid when its view is at least the receiver's current view.

- `A22` is enabled for a replica with status `ViewChange` and `V13` FALSE that
  holds at least `(ReplicaCount div 2) + 1` valid reports. It has no primary
  guard. It independently chooses the greatest valid view number, the log
  with greatest last-normal-view and then operation number, and the greatest
  commit number. These choices need not come from the same report. The step
  sets the status to `Normal`, the view and `V7` to the chosen view, the log
  to the chosen log, `V9` to the length of that log, and `V6` to the chosen
  commit number. It sets every entry of the replica's `V10` function to zero,
  sets `V13` to TRUE, and clears `V11`. It does not change `V14` or `V12`. In
  the same step, it broadcasts one start-view with the chosen view, log,
  operation number, and commit number.
- `A16` is enabled when a start-view addressed to the receiver has a view at
  least the receiver's view. It has no status guard. It adopts the message's
  view, log, operation number, and commit number. It sets the status to
  `Normal`, sets `V7` to the message view, clears `V11`, and sets `V14`,
  `V12`, and `V13` to FALSE. It does not change `V10`. It consumes the
  message. In the same step, it sends one acknowledgment to the primary of
  the message view only when the receiver's previous commit number is below
  the message's operation number. That acknowledgment carries the message
  view and the message operation number.

`A7` controls schedulable replicas. It is enabled only while `V5` is below
`NoProgressChangeLimit`. It selects a set of at most `ReplicaCount div 2`
replicas, sets `V4` to TRUE exactly for those replicas, and increases `V5` by
one. `Next` includes all normal, view-change, network, and progress actions.

`O40(r)` and `O17(r)` return the current and last normal views. `O29(v)`
selects replica `1 + ((v - 1) % ReplicaCount)`. `O16(r)` tests whether `r` is
that primary. `O6(r)` tests that `r` is not paused. `O19(a, b)` returns the
smaller value. `O20` constructs a start-view-change record. `O38` updates the
do-view-change tracker as described above. `O39` tests whether a tracked
report has at least the current view.

`O32` adds one to the count of a message, and it adds an absent message with
count one. `O33` adds an absent message with count zero, and it adds one to
the count of a present message. `A21` sends only when the message is absent. `O34`,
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
