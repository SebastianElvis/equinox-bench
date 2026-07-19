# Shared-slot batch reclamation

Produce an executable module named `Solution` and a TLC configuration. The
model is finite; all constants are supplied by the evaluator.

## Model

Clients retire allocated nodes in batches. Entered clients share directory
slots rather than owning private slots. A directory initially exposes a
bounded prefix of the finite slot set and may expose one previously disabled
slot at a time. Exposing a new slot never removes or hides an old one.

## State

Use exactly the observable variables and parameterized actions declared in
`task.yaml`. A free node has birth era zero. A nonempty batch records the
minimum, not maximum, birth era among its members. A held batch has its own
recorded protection slot and protection era; protecting another batch must not
overwrite that record.

The public representations are exact:

- `NodeLife == {"free", "live", "retired", "reclaimed"}`;
- `BatchLife == {"free", "open", "publishing", "published", "reclaimed"}`;
- `MaybeClient == Client \cup {None}`;
- `ClientPhase == {"idle", "active", "leaving", "stalled"}`; and
- `MaybeSlot == Slot \cup {None}`.

The lifecycle and phase values are quoted strings with exactly those
spellings. `None` is the supplied distinguished model value, not the string
`"None"`.

## Entry and access

`Enter(client, slot)` is one atomic step: it increments the selected enabled,
usable slot's active count and returns the insertion sequence currently visible
at that slot as the client's entry handle. An active client may touch several
different batches. Each touch monotonically raises the shared slot's access
era and records a separate `(slot, era)` pair for that client and batch.
Releasing one held batch clears only that batch's protection record.

## Retirement and publication

A client opens an empty batch, adds one or more distinct live nodes, and seals
it. Adding a node retires it and updates the batch's minimum birth era.

Publication considers every currently enabled slot. A usable slot is relevant
when it has an active entrant and its access era is at least the batch minimum
birth era. Inserting into a relevant slot increments that slot's sequence,
records the insertion stamp, and captures exactly the active clients whose
current entry uses that slot and predates the new stamp. These captured clients
are added to the batch's acknowledgement obligation and its reference count.
A slot may be skipped only if it is unusable, inactive, or has access era
strictly older than the batch minimum. Publication finishes only after every
enabled slot has either been inserted or satisfies one of those skip
conditions.

## Leave, stalls, and growth

Leaving first removes the client from the slot's active count. The client then
acknowledges every published batch that captured its entry. Each acknowledgement
is unique, decrements the batch reference count once, and increases the
originating slot's acknowledgement evidence. The client returns idle only
after all its obligations are acknowledged and all of its held protections
are released.

An entered client may become indefinitely stalled. A slot can become unusable
only when its acknowledgement evidence reaches the supplied threshold, it is
still occupied, and every current occupant is stalled. If all enabled slots
are unusable, one fresh slot may be enabled. Older enabled slots remain in the
directory and retain their state.

## Reclamation and progress

A published batch can be reclaimed only when its reference count is zero and
no client holds it. Reclamation changes every member node from retired to
reclaimed.

The required progress guarantee is aggregate and conditional. Under weak
fairness for internal publication, leave traversal, directory growth, and
reclamation steps, a non-stalled operation whose continuation remains enabled
eventually finishes. A published batch with no outstanding acknowledgements is
eventually reclaimed only if it eventually remains unheld forever; a transient
unheld state does not create an unconditional progress obligation. Do not
claim per-client wait-freedom. Environment choices such as allocation,
entering, touching, starting retirement, releasing a held batch, or stalling
are not required to occur.

## Properties and deliverables

Define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`. `Safety` must include type correctness and prevent
use-after-reclamation, premature reclamation, lost acknowledgement
obligations, nonmonotone access information, and directory shrinkage.
Auxiliary state is allowed, but the observable API may not be renamed or
omitted. Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and only
declared helper modules.
