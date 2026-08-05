# Natural-language formalization task

## Model

Model a fixed integer-indexed replica group and commands `Values`. Each view
has a deterministic primary. Replicas are `Normal` or in `ViewChange`.
`StartViewOnTimerLimit` bounds timer changes and `NoProgressChangeLimit`
bounds explicit liveness pauses.

## State

Maintain `V15`, bag `V3`, and per-replica status, log, view,
operation number, commit number, peer operation numbers, last normal view,
and flags for sent do-view-change and start-view messages. Received
view-change evidence remains in the message bag rather than in separate
receive-set variables. `V4` and its counter control which replicas
can step; auxiliary variables track timer changes and acknowledged commands.

`ReplicaCount` is a positive integer and `V15` contains exactly the
integers from one through `ReplicaCount`, inclusive. `StartViewOnTimerLimit` and
`NoProgressChangeLimit` are natural bounds. View, operation, commit, last
normal view, progress-count, timer-count, identifier, and message
multiplicity data are natural numbers. `V13` maps replicas to the two
status values; `V8` maps replicas to sequences of log entries;
`V14`, `V9`, `V6`, and
`V7` map replicas to naturals; `V10` maps
each replica to a replica-to-natural function; the sent flags and
`V4` map replicas to Booleans; `V3` is a finite function from
message records to positive pending-delivery counts; and
`V1` is a finite partial function from `Values` to Booleans.

Initially, `V15` contains the positive integers through `ReplicaCount`.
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
`O17` helper with a natural `request_number` field, but no action in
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
notification. `A7` independently toggles scheduling progress.

## Faults

Messages may be delayed, duplicated, or dropped. Replicas do not restart in
this reduced model and are not Byzantine.

## Fairness

`Spec` has no fairness. `A6` adds the source model's explicit
`A5` formula, which combines weak-fair progress constraints and
assumptions encoded by `V4`.

More exactly, `A5` applies weak fairness to every action except
`A7`: `A21`, both start-view-change receives,
`A18`, both do-view-change receives, `A20`, `A16`, and the four
normal-operation actions. A continuously enabled instance of each combined
action must eventually occur.

## Properties

`O20`, `O2`, and
`O1` are safety checks. `A1`,
`O3`, `O7`, and
`O21` diagnose view and operation convergence.

Precisely, `O20` forbids two replicas from having different
entries at an index committed by both. `O2`
requires each acknowledged command to occur in a strict majority of replica
logs, while `O1` requires it in at least one.
`O33` is the constant true predicate in this pinned variant.
`A1` recognizes exhaustion of timer-driven changes when
a paused replica is the primary selected by a strict majority's current
views. Unless that exception holds, `O3` requires all
unpaused replicas to be `Normal` in one view. `O7` requires
that predicate to recur infinitely often. `O21`
requires every command recorded in `V1` eventually either to
appear at all unpaused replicas or at none of them, with the blocked exception
treated as paused.

## Observable Interface

Expose exactly:

- Constants: `ReplicaCount`, `Values`, `StartViewOnTimerLimit`,
  `NoProgressChangeLimit`, `Normal`, `ViewChange`, `PrepareMsg`,
  `PrepareOkMsg`, `StartViewChangeMsg`, `DoViewChangeMsg`, `StartViewMsg`,
  `Nil`
- Variables: `V15`, `V3`, `V13`, `V8`,
  `V14`, `V9`, `V6`,
  `V10`, `V7`, `V11`, `V12`,
  `V4`, `V5`, `V2`, `V1`
- Actions: `A9`, `A14`, `A15`,
  `A4`, `A21`, `A11`, `A13`,
  `A18`, `A10`, `A12`, `A20`, `A16`,
  `A7`
- Operators: `Init`, `A22(r, m)`, `O12(r)`, `Next`, `Spec`,
  `A6`, `A5`, `O33`, `O20`,
  `O2`, `O1`,
  `A1`, `O3`,
  `O7`, `O21`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the
higher-view shortcut and delivery-count behavior.
