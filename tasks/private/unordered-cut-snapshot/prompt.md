# Reliable unordered prefix-cut snapshot

## Model

There is a finite set `Proc` of at least two processes, a finite nonempty set
`Value`, and a positive integer `MaxSend`.  Every ordered pair of distinct
processes is a reliable directed channel.  A sender may emit at most
`MaxSend` application messages on each outgoing channel.  The protocol takes
at most one global snapshot.

## State

Each process has a natural-number application counter.  Each directed link has
a monotonically increasing sent sequence number starting at zero.
Application messages in flight record source, destination, sequence number,
and value.

Each process has phase `"idle"`, `"recorded"`, or `"done"`.  A recorded
process stores its application counter as `localSnap`.  It also retains, per
incoming sender, every application message delivered after that local record.
For every incoming link it records whether the sender's cut is known, the
advertised cut number, and the classified channel-snapshot messages.
Cut advertisements in flight contain source, destination, and a frozen
sequence limit.

## Communication

Application messages and cut advertisements are reliable, nonduplicating, and
unordered.  Either kind may overtake the other.  Sequence numbers are local to
an ordered source/destination link.  Sending an application message does not
change either endpoint's application counter; delivery increments the
destination counter by one.

## Transitions

`Send(p,q,v)` requires distinct processes and remaining capacity on link
`p` to `q`.  It increments that link's sequence number and inserts the
corresponding application message into the unordered network.

`Deliver(p,q,s)` removes the unique in-flight application message from `p` to
`q` with sequence `s` and increments `q`'s application counter.  If `q` has
already recorded, the message is retained in its post-record receipt set for
incoming link `p`.  If `q` already knows `p`'s advertised cut and `s` is at
most that frozen cut, the message is also inserted into the classified channel
snapshot for that link.

`StartSnapshot(r)` is enabled only before any process has recorded.  It records
`r`'s local application counter, changes `r` to `"recorded"`, and emits one
cut advertisement on each outgoing link.  Each advertisement freezes the
sequence number that `r` had sent on that link.

`DeliverCut(p,q)` removes the in-flight cut advertisement from `p` to `q`.
If `q` is still idle, this event first records `q`'s current application
counter, changes it to `"recorded"`, and emits `q`'s frozen outgoing cuts.
In all cases it records the advertised incoming cut from `p`.  It initializes
that link's classified channel snapshot from post-record messages whose
sequence is at most the advertised cut.  A link's cut is delivered at most
once.

`FinishSnapshot(p)` changes a recorded process to `"done"` only after it knows
every incoming cut and no application message from any sender with sequence at
most the corresponding advertised cut remains in flight.  Finishing changes
no recorded snapshot data.

## Faults

There is no loss, duplication, corruption, crash, or recovery.  Processes and
either network may pause indefinitely in designated unfair evaluator variants.
The ordering adversary may deliver any currently in-flight item.

## Fairness

The main specification applies weak fairness separately to the aggregate
application-delivery, cut-delivery, and snapshot-finish systems.  Sending and
starting a snapshot are not fair.  Hidden variants remove selected fairness
obligations.

## Properties

`TypeOK` states the complete declared type invariant.  `Safety` requires
recorded local states to remain no greater than current application state and,
for every completed process and incoming link, its channel snapshot to contain
exactly the messages delivered after the local record whose sequence is in the
sender's frozen advertised prefix.  No post-cut message may be classified.

`Liveness` states that once any snapshot has started, all processes eventually
reach `"done"` under the stated fairness.  `StateConstraint` supplies only the
finite bounds needed by the three model configurations.

## Observable Interface

Use these exact public type aliases:

- `Phase == {"idle", "recorded", "done"}`
- `Message == [src: Proc, dst: Proc, seq: 1..MaxSend, val: Value]`
- `Marker == [src: Proc, dst: Proc, limit: 0..MaxSend]`

The module must expose these variables with these exact types:

- `app`: `[Proc -> Nat]`
- `sentSeq`: `[Proc -> [Proc -> 0..MaxSend]]`
- `network`: `SUBSET Message`
- `phase`: `[Proc -> Phase]`
- `localSnap`: `[Proc -> Nat]`
- `postRecord`: `[Proc -> [Proc -> SUBSET Message]]`
- `cutKnown`: `[Proc -> [Proc -> BOOLEAN]]`
- `cut`: `[Proc -> [Proc -> 0..MaxSend]]`
- `channelSnap`: `[Proc -> [Proc -> SUBSET Message]]`
- `markers`: `SUBSET Marker`

It must expose actions `Send(p,q,v)`, `Deliver(p,q,s)`,
`StartSnapshot(r)`, `DeliverCut(p,q)`, and `FinishSnapshot(p)`, plus
operators `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`.

Auxiliary variables and operators are allowed, but the required observable
variables and action signatures may not be renamed or omitted.

The evaluator runs candidate-authored `Safety` and `Liveness` diagnostically.
Hidden evaluator properties remain authoritative, so trivial candidate
properties cannot make an incorrect protocol pass.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and any declared
local helper modules.  Direct TLA+ and PlusCal are accepted; PlusCal is scored
after translation.
