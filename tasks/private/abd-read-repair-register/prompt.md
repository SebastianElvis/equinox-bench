# Majority register with read repair

## Model

`Client` is a finite set with at least two members. `Replica` is a finite set
with at least three members. `Value` is a finite nonempty set. `Bottom` is
distinct from every client, replica, and value. `Writer` is one distinguished
member of `Client`. `MaxSeq` is a positive natural-number bound. A quorum is
any subset containing strictly more than half of all replicas.

Each client performs at most one operation in this bounded task. Only `Writer`
may write; any client may read.

## State

Use these exact public aliases and TLA+ set expressions:

- `Phase == {"idle", "query", "propagate"}`;
- `Operation == {"none", "read", "write"}`;
- `Timestamp == 0..MaxSeq`;
- `MaybeValue == Value \cup {Bottom}`;
- `ReplicaTimestampMap == [Replica -> Timestamp]`; and
- `ReplicaValueMap == [Replica -> MaybeValue]`.

The required observable variables have these exact types:

- `phase \in [Client -> Phase]`;
- `operation \in [Client -> Operation]`;
- `pendingValue \in [Client -> MaybeValue]`;
- `responses \in [Client -> SUBSET Replica]`;
- `responseSeq \in [Client -> ReplicaTimestampMap]`;
- `responseValue \in [Client -> ReplicaValueMap]`;
- `propSeq \in [Client -> Timestamp]`;
- `propValue \in [Client -> MaybeValue]`;
- `writeAcks \in [Client -> SUBSET Replica]`;
- `replicaSeq \in ReplicaTimestampMap`;
- `replicaValue \in ReplicaValueMap`;
- `up \in SUBSET Replica`;
- `result \in [Client -> MaybeValue]`;
- `done \in [Client -> BOOLEAN]`;
- `startSeq \in [Client -> Timestamp]`;
- `lastCompletedSeq \in Timestamp`; and
- `lastCompletedValue \in MaybeValue`.

The quoted operation literal `"none"` is distinct from the supplied model
value `Bottom`, even if a TLC configuration prints `Bottom` using the model
value identifier `none`.

Expose every variable and exact type listed in `task.yaml`. Replica
timestamps and values are persistent. Each client has a phase in exactly
`{"idle", "query", "propagate"}` and an operation in exactly
`{"none", "read", "write"}`. Query responses are frozen into the
client's `responseSeq` and `responseValue` maps when received. The selected
pair is stored in `propSeq` and `propValue`.

Initially all clients are idle and unfinished, all replicas are up and store
timestamp zero with value `Bottom`, all response and acknowledgement sets are
empty, and no completed write or read result exists.

## Communication

Communication is abstracted as nondeterministic receipt of query responses
and propagation acknowledgements. Only an up replica can respond. A response
or acknowledgement already collected remains collected if that replica later
crashes. Duplicate receipts have no additional effect.

## Transitions

- `BeginWrite(v)` is enabled only for the distinguished writer while it is
  idle and unfinished, for `v` in `Value`. It starts a write query, records
  `v` as pending, and clears the writer's response and acknowledgement sets.
- `BeginRead(c)` is enabled for an idle unfinished client `c`. It starts a
  read query, clears its pending value, result, responses, and
  acknowledgements, and records the current `lastCompletedSeq` in
  `startSeq[c]`.
- `QueryAck(c, r)` is enabled when client `c` is querying and replica `r` is
  up. It adds `r` to that client's response set and freezes that replica's
  current timestamp and value in the client's response maps. A replica
  already in the response set cannot respond again.
- `Select(c)` requires a quorum of frozen responses. Let `m` be their maximum
  timestamp. All non-bottom response values at timestamp `m` agree. A read
  selects timestamp `m` and its value, including `Bottom` when `m` is zero. A
  write requires `m < MaxSeq`, selects timestamp `m + 1`, and selects its
  pending value. The client enters propagation and clears its propagation
  acknowledgements.
- `PropagateAck(c, r)` is enabled while `c` is propagating and `r` is up. A
  strictly newer selected timestamp overwrites both persistent fields. An
  equal timestamp must already have the same value. An older selected pair is
  acknowledged while the replica retains its newer persistent pair. In every
  case the replica is added to the client's acknowledgement set and cannot
  acknowledge twice.
- `Finish(c)` requires a quorum of propagation acknowledgements. A read stores
  the selected value in `result[c]`; a write advances
  `lastCompletedSeq`/`lastCompletedValue` to its selected pair. The client
  becomes idle and permanently done. Finishing changes no replica state.
- `Crash(r)` removes an up replica from `up` and erases no persistent or
  collected state.
- `Recover(r)` returns a crashed replica to `up` with all persistent state
  unchanged.

Every transition leaves all state not explicitly mentioned unchanged.

## Faults

Replicas are crash-recovery. A replica may pause or crash at any point, but
its stored timestamp/value pair survives. Clients do not crash. There are no
Byzantine faults.

## Fairness

For every client and replica, `QueryAck(c,r)` and `PropagateAck(c,r)` are
weakly fair. `Select(c)` and `Finish(c)` are weakly fair for every client.
Begin, crash, and recovery actions have no fairness requirement.

## Properties

`Safety` includes exact typing, timestamp/value consistency, monotonic
replica persistence, and completion discipline. Every completed read returns
the value paired with its propagated timestamp and its timestamp is at least
the `lastCompletedSeq` observed when the read began. Every completed write is
represented by `lastCompletedSeq` and `lastCompletedValue`.

`Liveness` is conditional: if a begun operation eventually has one fixed
quorum of replicas continuously up, it eventually becomes done.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and progress properties
remain authoritative.

## Observable Interface

Use every variable, action signature, and required operator exactly as
declared by `task.yaml`. Auxiliary state is allowed.

## Deliverables

Submit the standard direct-TLA+ or PlusCal package.
