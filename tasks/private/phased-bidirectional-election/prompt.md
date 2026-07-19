# Phased bidirectional election

## Model

There are `N` participants numbered consecutively from zero through `N - 1`
on a bidirectional ring.  `N` is at least two.  A larger number has higher
priority.  Clockwise and counterclockwise neighbors are computed modulo `N`.
Execution is asynchronous and interleaves atomic actions.

`MaxPhase` is a finite exploration bound supplied by the configuration.
Every supplied configuration makes it large enough for the maximum-priority
participant to send a probe around the whole ring.

## State

Use these exact public aliases and TLA+ set expressions:

- `Node == 0..(N - 1)`;
- `Direction == {"cw", "ccw"}`;
- `Status == {"active", "passive", "leader"}`;
- `Kind == {"probe", "reply"}`; and
- `MessageType == [kind : Kind, origin : Node, round : 0..MaxPhase,
  dir : Direction, hops : Nat, at : Node]`.

The required observable variables have these exact types:

- `status \in [Node -> Status]`;
- `phase \in [Node -> 0..MaxPhase]`;
- `awaiting \in [Node -> SUBSET Direction]`; and
- `messages \in SUBSET MessageType`.

Each participant has an exact status string from `{"active", "passive",
"leader"}`, a current phase in `0..MaxPhase`, and a set of directions from
which it is still awaiting replies.  The exact direction strings are `"cw"`
and `"ccw"`.

The network is a set of message records.  Every record has exactly these
fields:

- `kind`: `"probe"` or `"reply"`;
- `origin`: the participant that launched the exploration;
- `round`: the origin's phase when it was launched;
- `dir`: the original exploration direction, `"cw"` or `"ccw"`;
- `hops`: a nonnegative remaining probe distance, or zero for a reply; and
- `at`: the participant currently holding the message.

Set semantics are intentional: there is at most one message with a given
complete record value.

## Communication

Communication is reliable but arbitrarily delayed.  Each message-processing
action consumes one eligible record and either discards it or replaces it
with the next record.  Probe movement follows `dir`.  Reply movement follows
the opposite of `dir`.  Messages are neither duplicated nor forged.

## Transitions

Initially every participant is active in phase zero, awaits no replies, and
the network is empty.

`Launch(p)` is enabled when `p` is active and awaits no replies.  The current
phase may equal `MaxPhase`; that final phase is needed for the traversal that
establishes leadership.  It places one probe at each neighbor.  Both
probes carry origin `p`, the current phase, their respective direction, and
remaining distance `2^phase - 1`.  It records that replies from both
directions are awaited.

The following actions each choose one eligible message currently at `p`.

`SuppressProbe(p)` consumes a probe from a lower-priority origin when `p` is
active.  It changes no local election state.

`ForwardProbe(p)` consumes a non-returning probe with positive remaining
distance that is not suppressible.  If its origin has higher priority and
`p` is active, `p` becomes passive and its awaiting set is cleared.  The
action moves the probe one participant farther in its original direction and
decrements its remaining distance.

`TurnProbe(p)` handles the same nonsuppressible case at remaining distance
zero.  If its origin has higher priority and `p` is active, `p` becomes
passive and its awaiting set is cleared.  It replaces the probe with a reply
at the neighbor opposite the original direction.  The reply preserves the
origin, phase, and original direction, and has zero hops.

`ReturnProbe(p)` consumes a probe whose origin is `p`.  It declares `p` the
leader and clears its awaiting set.  This is the only transition that creates
a leader.

`ForwardReply(p)` consumes a reply not yet at its origin and moves it one
participant opposite its original probe direction.

`AcceptReply(p)` consumes a reply at its active origin when its phase equals
the origin's current phase and that direction is still awaited.  It removes
that direction from the awaiting set.  If this was the second and final
reply, it also increments the current phase by one.  The final-reply case is
enabled only below `MaxPhase`.

`DiscardReply(p)` consumes a reply at its origin if the origin is no longer
active, its phase is obsolete, or that direction is no longer awaited.

## Faults

There are no crashes, Byzantine faults, message losses, message duplication,
or topology changes.  Arbitrary delay and arbitrary action interleaving are
the only adversarial behavior.

## Fairness

Weak fairness is required separately for launching and for each of the seven
message-processing action families at every participant.  Fairness must
ensure that a continuously processable message cannot remain forever merely
because other participants continue taking steps.  Stuttering remains
allowed when no action is enabled.

## Properties

`TypeOK` states all exact finite types and message-record constraints.

`Safety` requires:

- at most one participant is a leader;
- every leader is the maximum-numbered participant;
- awaiting directions are empty for passive and leader participants; and
- all messages have well-formed routes, phases, and distances.

`Liveness` requires that the maximum-numbered participant eventually becomes
leader under the stated fairness.

`StateConstraint` provides only finite-state exploration bounds and must not
weaken the protocol.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

## Observable Interface

Expose exactly these observable variables:

- `status`
- `phase`
- `awaiting`
- `messages`

Expose these parameterized actions:

- `Launch(p)`
- `SuppressProbe(p)`
- `ForwardProbe(p)`
- `TurnProbe(p)`
- `ReturnProbe(p)`
- `ForwardReply(p)`
- `AcceptReply(p)`
- `DiscardReply(p)`

Additional helper operators and auxiliary state are allowed, but the required
observable state and actions may not be renamed or omitted.

## Deliverables

Provide a module named `Solution` with `Init`, `Next`, `Spec`, `TypeOK`,
`Safety`, `Liveness`, and `StateConstraint`, plus all required actions.
Provide a TLC configuration and declare any helper modules.
