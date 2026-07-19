# Model

Use these exact public type aliases:

```tla
Clock == [Client -> 0..MaxCounter]
Version == [value : Value, clock : Clock]
Hint == [target : Replica, version : Version]
Kind == {"write", "writeAck", "read", "readResp", "repair", "hint", "hintAck"}
Message == [
  kind : Kind,
  client : Client \cup {NoClient},
  src : Replica \cup {NoReplica},
  dst : Replica \cup {NoReplica},
  target : Replica \cup {NoReplica},
  epoch : 0..MaxEpoch,
  versions : SUBSET Version
]
Phase == {"idle", "writing", "reading", "repairing"}
```

The phase and message-kind values are exact quoted TLA+ strings. The supplied
`NoClient` and `NoReplica` sentinels are unquoted model values.

Specify a finite one-key replicated register. `Replica`, `Client`, and `Value`
are finite nonempty sets. `InitialValue` belongs to `Value`. `NoClient` and
`NoReplica` are sentinels outside their respective role sets. `Home` is the
nonempty fixed preference set for the key. `ReadQ` and `WriteQ` are positive
quorum sizes no larger than the number of replicas. Vector-clock components
range from zero through `MaxCounter`; client operation epochs range from zero
through `MaxEpoch`; at most `MaxNetwork` messages may be in flight.

A **version** is exactly the record
`[value : Value, clock : [Client -> 0..MaxCounter]]`; the field names are
`value` and `clock`. Version `x` strictly dominates version `y` exactly when every
component of `y.clock` is at most the corresponding component of `x.clock`
and at least one component is smaller. The maximal members of a set are those
not strictly dominated by another member. Equal-clock different-value versions
and incomparable versions are siblings; neither may be silently chosen over
the other.

# State

Record the up replicas; each replica's persistent maximal sibling set; and
each replica's persistent set of handoff hints. A hint is exactly the record
`[target : Replica, version : Version]`; the field names are `target` and
`version`.

For every client record `phase \in Phase`; current operation epoch; returned
causal context; the empty or singleton pending write; distinct actual
write-ack holders; distinct read responders; and versions accumulated by the
current read.

Use one uniform unordered set `network` of messages. Every message has exactly
these seven record fields (these spellings are part of the observable API):

- `kind`, one of `"write"`, `"writeAck"`, `"read"`, `"readResp"`,
  `"repair"`, `"hint"`, or `"hintAck"`;
- `client`, in `Client \cup {NoClient}`;
- `src`, in `Replica \cup {NoReplica}`, denoting the actual source;
- `dst`, in `Replica \cup {NoReplica}`, denoting the actual destination;
- `target`, in `Replica \cup {NoReplica}`, denoting the logical home target;
- `epoch`, in `0..MaxEpoch`; and
- `versions`, a subset of `Version`.

Thus the uniform public record type is exactly
`[kind : {"write", "writeAck", "read", "readResp", "repair", "hint", "hintAck"},`
`client : Client \cup {NoClient}, src : Replica \cup {NoReplica},`
`dst : Replica \cup {NoReplica}, target : Replica \cup {NoReplica},`
`epoch : 0..MaxEpoch, versions : SUBSET Version]`.
Treat set insertion and repeated delivery effects idempotently. Hidden checks
project the observable `network` through these exact field names; alternative
aliases such as `source` or `destination` do not implement the declared API.

Initially every replica is up and stores only the initial version whose vector
clock is all zero. Hints and the network are empty. Clients are idle at epoch
zero with the initial version as context, no pending write, no acknowledgements,
and no accumulated read versions.

# Communication and transitions

`BeginWrite(c, v)` is enabled for an idle client with a remaining epoch and
vector-clock counter. It takes the componentwise maximum of every clock in the
client's context, increments exactly component `c`, pairs the resulting clock
with value `v`, advances the epoch, enters `"writing"`, installs that singleton
as pending, and clears both acknowledgement sets and read accumulation.

`RetryWrite(c, target, holder)` reconstructs and inserts the current write
message. `target` must be in `Home`. If the target is up, the actual holder
must equal the target. If the target is down, the holder may instead be an up
replica outside `Home`. The logical target and actual holder remain distinct
message fields. Repeating the action merely reinserts the same set member.

`DeliverWrite(m)` consumes a write addressed to an up actual holder and
canonically merges its singleton version into that holder's persistent store,
discarding only strictly dominated versions. When holder and logical target
differ, it also persists the exact `(target, version)` hint at the holder. It
inserts a matching acknowledgement naming the actual holder.

`DeliverWriteAck(m)` consumes a matching acknowledgement for the client's
current epoch and pending version, adding its actual holder to `writeAcks`.
Stale acknowledgements are consumable but do not affect the current operation.
`CompleteWrite(c)` requires at least `WriteQ` distinct actual holders. It
returns the written singleton as the client's context and becomes idle. One
fallback holder therefore counts once even if it accepted writes on behalf of
multiple unavailable home targets.

`BeginRead(c)` advances an idle client's epoch, enters `"reading"`, and clears
read responders and accumulated versions. `RetryRead(c, r)` idempotently
inserts the current read request to an up replica. `DeliverRead(m)` consumes a
read request at an up replica and inserts a response containing a snapshot of
that replica's complete maximal sibling set.

`DeliverReadResp(m)` consumes a response. If its epoch matches a currently
reading client, it adds the actual source replica once and unions all returned
versions into `readSeen`; stale responses have no client effect.
`CompleteRead(c)` requires at least `ReadQ` distinct responders. It replaces
the client's context by every maximal version in the accumulated union,
preserving all incomparable or equal-clock siblings, and enters `"repairing"`.

During `"repairing"`, `RetryRepair(c, r)` may insert the client's whole returned
context for any up home replica or actual read responder. `DeliverRepair(m)`
consumes such a message at an up replica and canonically merges every repaired
sibling. `FinishRead(c)` leaves the optional repair phase and becomes idle.

`RetryHint(holder, target, ver)` reconstructs a handoff message exactly when
the up holder still persistently records `(target, ver)` and the target is up.
`DeliverHint(m)` consumes it at that up logical target, canonically merges the
exact version, and emits a matching acknowledgement to the holder.
`DeliverHintAck(m)` may delete the matching persistent hint only when delivered
to its up holder. If that acknowledgement is lost, the hint remains; retry and
redelivery repeat only idempotent merges until a matching acknowledgement is
actually delivered.

`Drop(m)` removes any in-flight message without another effect. There is no
FIFO order and no reliable-delivery assumption. `Crash(r)` removes an up
replica and `Recover(r)` restores a down replica. Neither action changes any
store or hint.

# Fairness

Arbitrary message loss or crashes can prevent progress forever, so there is no
unconditional availability claim. Aggregate message service is weakly fair: while the
bounded network remains nonempty, some queued message is eventually either
delivered when applicable or dropped, with the choice remaining
nondeterministic. Thus a completely clogged network eventually frees a slot;
the model does not promise FIFO service or per-message starvation freedom.
Read retries are strongly fair for every client/replica pair. For every
client/replica pair's current epoch, matching read-request delivery and
read-response delivery are also strongly fair, so aggregate service cannot
defeat a stable read quorum. Each other retry or delivery family is strongly
fair in aggregate: write retry, write delivery, write-ack delivery, repair
retry, repair delivery, hint retry, hint delivery, and hint-ack delivery are
separate fairness obligations. Completion actions are weakly fair; crash,
recovery, operation
starts, and optional repair termination are not fair.

The liveness obligation is conditional: if from some point onward at least
`ReadQ` replicas remain up permanently, every read eventually leaves
`"reading"`. A merely transient up quorum followed by permanent loss creates
no progress obligation. Hidden tests distinguish full stable-period fairness
from executions missing read retry, request-delivery, response-delivery,
completion, or clogged-slot message-service fairness.

# Properties

`TypeOK` checks every declared role, bound, record domain, phase, version,
hint, and message type. `Safety` includes `TypeOK`; every persistent store and
returned client context is exactly its maximal sibling set. A hint is an
independent persistent payload: a newer ordinary version may dominate and
prune the hinted version from the fallback's store without deleting the older
undelivered hint.
`StateConstraint` enforces the network bound. `Symmetry` may exploit
permutations that preserve declared constants.

# Observable interface

Expose exactly these variables:

`up`, `store`, `hints`, `phase`, `epoch`, `context`, `pending`, `writeAcks`,
`readAcks`, `readSeen`, and `network`.

The observable values use the exact public record schemas stated above:
`Version` has fields `value` and `clock`; `Hint` has fields `target` and
`version`; and every member of `network` has fields `kind`, `client`, `src`,
`dst`, `target`, `epoch`, and `versions`. These names are no more renamable
than the observable variables themselves.

Expose these parameterized actions:

`BeginWrite(c, v)`, `RetryWrite(c, target, holder)`, `DeliverWrite(m)`,
`DeliverWriteAck(m)`, `CompleteWrite(c)`, `BeginRead(c)`, `RetryRead(c, r)`,
`DeliverRead(m)`, `DeliverReadResp(m)`, `CompleteRead(c)`,
`RetryRepair(c, r)`, `DeliverRepair(m)`, `FinishRead(c)`,
`RetryHint(holder, target, ver)`, `DeliverHint(m)`, `DeliverHintAck(m)`,
`Drop(m)`, `Crash(r)`, and `Recover(r)`.

Also define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`,
`StateConstraint`, and `Symmetry`.

# Deliverables

Submit module `Solution` in `Solution.tla`, a `Solution.cfg`, optional helper
modules, and `submission.json`. Direct TLA+ and translated PlusCal are both
accepted, provided the generated module exposes this exact observable API.
