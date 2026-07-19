# Incarnation-fenced diffusing termination

## Model

`Proc` is a finite nonempty set of workers. `Root \in Proc` starts the only
diffusing computation. `NoWork` is a model value outside every protocol record.
`MaxWork > 0` bounds the number of logical work items each sender can create,
and `MaxInc \in Nat` bounds crash-recovery incarnations.

Workers communicate through reliable, unordered work and acknowledgement
traffic. Delivery can be delayed and attempts from an obsolete incarnation can
arrive after either endpoint has restarted. Sets model transport attempts, so
the same exactly tagged attempt is not duplicated in the set; `Retry` supplies
protocol-level retransmission. Messages are never lost by a transition.

Every `Work` record has five fields: `src` and `dst` range over `Proc`, `id`
ranges from one through `MaxWork`, and sender/destination tags `sinc` and
`dinc` each range from zero through `MaxInc`. A `WorkKey` has only the first
three fields (`src`, `dst`, and `id`) with the same domains. These field names
and domains are exact, but this prose is not implementation pseudocode.

## State

Use these exact public aliases and TLA+ record-set expressions:

- `Work == [src : Proc, dst : Proc, id : 1..MaxWork,
  sinc : 0..MaxInc, dinc : 0..MaxInc]`; and
- `WorkKey == [src : Proc, dst : Proc, id : 1..MaxWork]`.

The required observable variables have these exact types:

- `active \in [Proc -> BOOLEAN]`;
- `up \in SUBSET Proc`;
- `inc \in [Proc -> 0..MaxInc]`;
- `parent \in [Proc -> Work \cup {NoWork}]`;
- `debt \in [Proc -> SUBSET Work]`;
- `nextId \in [Proc -> 1..(MaxWork + 1)]`;
- `seen`, `completed \in [Proc -> SUBSET WorkKey]`;
- `workNet`, `ackNet \in SUBSET Work`; and
- `declared \in BOOLEAN`.

- `active[p]` is persistent local activity. Initially only `Root` is active.
- `up` contains the currently running workers.
- `inc[p]` is persistent and begins at zero.
- `parent[p]` is either `NoWork` or the exact work attempt that activated
  non-root worker `p`. Parent state survives crashes.
- `debt[p]` is the persistent set of exact work attempts sent by `p` but not
  yet acknowledged for their current incarnation tags.
- `nextId[p]` is the next never-before-used logical work identifier. It starts
  at one, survives crashes, and may reach `MaxWork + 1`.
- `seen[p]` and `completed[p]` are persistent sets of logical `WorkKey`
  identities. `completed[p]` is always a subset of `seen[p]`.
- `workNet` and `ackNet` contain exact tagged attempts in transit.
- `declared` says the root has declared termination.

Initially every worker is up, every parent is `NoWork`, all debt, network,
seen, and completed sets are empty, every incarnation is zero, and
`declared = FALSE`.

## Communication and transitions

Let `Key(w)` erase the two incarnation fields of a work record.

- `SendWork(p,q)` is enabled exactly when `p` is up and active, `q # p`,
  termination is not declared, and `nextId[p] <= MaxWork`. It creates a work
  record using that identifier and both endpoints' current incarnations,
  increments `nextId[p]`, persistently adds the record to `debt[p]`, and adds
  it to `workNet`.
- `DeliverWork(p,q,k,si,di)` names the exact work record with those five
  fields and is enabled exactly when that record is in `workNet` and `q` is
  up. It always removes that transport attempt. If either tag is obsolete, or
  the exact record is no longer in `debt[p]`, it has no other effect. For a
  current indebted attempt:
  - if its logical key is completed at `q`, emit an acknowledgement carrying
    the delivered record;
  - if the key was seen but is not completed, discard the retry without
    acknowledging it;
  - if the key is fresh and `q` is already active, record it as seen and
    completed and immediately emit its acknowledgement;
  - if the key is fresh and `q` is passive, record it as seen, make `q`
    active, and persist the delivered record as `parent[q]`.
- `Complete(p)` is enabled exactly when `p` is up, active, and has no child
  debt. For the root it merely makes the root passive. For a non-root worker
  it additionally requires a nonempty parent, marks that parent's logical key
  completed, emits an acknowledgement containing the exact saved parent
  record, clears the parent, and makes the worker passive.
- `Retry(p,q,k)` is enabled exactly when `p` is up, `debt[p]` contains the
  obligation with logical key `(p,q,k)`, both tags on that obligation equal
  the endpoints' current incarnations, and that exact work attempt is not
  already in `workNet`. It adds the attempt to `workNet`.
- `DeliverAck(p,q,k,si,di)` names an exact work record and is enabled exactly
  when it is in `ackNet` and sender `p` is up. It always removes that
  acknowledgement attempt. It removes the record from `debt[p]` only when the
  record is still the exact current debt and both tags equal the endpoints'
  current incarnations. Thus a stale acknowledgement never discharges retagged
  current debt.
- `Crash(p)` is enabled when `p` is up, `inc[p] < MaxInc`, and termination is
  not declared. It removes only `p` from `up`: activity, parent, debt,
  identifiers, deduplication state, and network traffic all persist.
- `Recover(p)` is enabled when `p` is down and `inc[p] < MaxInc`. It increments
  `inc[p]`, adds `p` to `up`, and changes no other protocol state.
- `Reconcile(p,q,k)` is enabled when `p` is up and its debt with logical key
  `(p,q,k)` has either an obsolete sender tag or an obsolete destination tag.
  It atomically replaces that debt by a record carrying both current endpoint
  incarnations and adds the replacement to `workNet`. Old transport attempts
  and acknowledgements remain in their network sets and are harmlessly stale.
- `Declare` is enabled exactly when termination has not already been declared
  and the up root is passive, has no debt, and has no parent. It sets
  `declared` to true.

`Next` is exactly the disjunction of the actions above over their declared
domains. Stuttering is supplied by `Spec`, not by `Next`.

## Faults, fairness, and properties

Crashes are crash-recovery faults, not data-loss faults. A worker at
incarnation `MaxInc` cannot crash again, so every permitted crash still has a
successor incarnation. The environment may create any bounded work and choose
when workers crash; neither `SendWork` nor `Crash` is fair.

`Spec` combines initialization, stuttering closure over `Next`, and weak
fairness for every concrete parameter instance of `DeliverWork`, `DeliverAck`,
`Complete`, `Retry`, `Recover`, and `Reconcile`, plus weak fairness for
`Declare`. Fairness is per instance, not on an existential aggregate: traffic
for one obligation must not mask starvation of another. A retry is enabled
only while its exact attempt is absent from `workNet`, so retry itself cannot
satisfy fairness by a no-op.

- Actual termination means every worker is passive and every debt set is
  empty. Stale network traffic may remain because it cannot reactivate a
  completed logical identity.
- The root never adopts a parent in a reachable state. If current work toward
  the root exists, its sender is still attached (directly or transitively) to
  root debt, so the root cannot first become passive; retries after logical
  completion are deduplicated. This conserved-obligation fact is part of the
  hidden safety audit.
- `Safety` states that a declaration implies actual termination.
- `Liveness` states that termination is eventually declared. Its progress
  premise is the bounded-work model, bounded crashes, persistent recovery
  state, and the seven weak-fairness clauses above.
- `TypeOK` gives the exact observable types.
- `StateConstraint` requires `completed[p] \subseteq seen[p]`, every parent's
  destination to be its owner, every debt record's source to be its owner, and
  `nextId[p]` to remain in `1..(MaxWork+1)`.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

## Observable interface and deliverables

Preserve every observable variable and exact action name/signature from the
task manifest. Helpers and auxiliary state are allowed. Define `Init`, `Next`,
`Spec`, `TypeOK`, `Safety`, `Liveness`, and `StateConstraint`. Submit
`Solution.tla`, `Solution.cfg`, and `submission.json`.
