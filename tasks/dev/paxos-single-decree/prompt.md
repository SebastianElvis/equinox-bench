# Paxos (single decree)

Write an executable TLA+ or PlusCal specification of plain, single-decree
Paxos. This task has no log, leader election, slots, reconfiguration, or
MultiPaxos optimization.

## Model

`Acceptor` and `Value` are finite nonempty sets. Ballots are the integers
`0..MaxBallot`. `None` is distinct from every value. `Quorum` is nonempty;
every quorum is a subset of `Acceptor`, and every two quorums intersect.

Messages are modeled as persistent sets: sending an identical message again
has no further observable effect. This abstracts arbitrary delay, loss, and
duplication while preserving every message that may eventually be delivered.
Processes may stop; safety does not rely on delivery or timing.

Promise records have fields `acc`, `bal`, `prevBal`, and `prevVal`. Proposal
records have fields `bal` and `val`. Accepted-vote records have fields `acc`,
`bal`, and `val`. Use exactly these field names and the observable state from
`task.yaml`.

The public representations are exact:

- `Ballot == 0..MaxBallot`;
- `MaybeValue == Value \cup {None}`;
- `PromiseRecord == [acc : Acceptor, bal : Ballot, prevBal : {-1} \cup Ballot, prevVal : MaybeValue]`;
- `ProposalRecord == [bal : Ballot, val : Value]`; and
- `AcceptedRecord == [acc : Acceptor, bal : Ballot, val : Value]`.

`None` is the supplied distinguished model value, not the string `"None"`.

## Initial state

For every acceptor, `maxPromised` and `acceptedBallot` are `-1`, and
`acceptedValue` is `None`. All four message sets and `learned` are empty.

## Transitions

`Phase1a(b)` sends prepare ballot `b` exactly once.

`Phase1b(a)` chooses a sent prepare ballot `b` strictly greater than
`maxPromised[a]`. It sets `maxPromised[a]` to `b` and adds a promise recording
`a`, `b`, and the acceptor's current `acceptedBallot[a]` and
`acceptedValue[a]`.

`Phase2a(b)` is enabled only if no proposal for ballot `b` exists and some
quorum has supplied promises for exactly `b`. If every matching promise from
that quorum reports `prevBal = -1`, the proposal may use any member of
`Value`. Otherwise it must use the value from a matching promise whose
nonnegative `prevBal` is maximal among all matching promises from the chosen
quorum. It adds exactly one proposal record.

`Phase2b(a)` chooses a sent proposal whose ballot is at least
`maxPromised[a]`. It sets all three acceptor fields to the proposal's ballot
and value, and adds the corresponding accepted-vote record. Reprocessing an
identical proposal is allowed and is observationally idempotent.

`Learn(v)` is enabled only if `v` is not already learned and some ballot has
accepted-vote records for `v` from every member of some quorum. It adds `v` to
`learned`.

## Properties and fairness

`TypeOK` checks the complete record and state types, the distinguished
constant, ballot bounds, quorum containment, and pairwise quorum
intersection.

`Safety` includes `TypeOK` and agreement: at most one value may be chosen and
every learned value is actually chosen. It also requires each accepted vote to
correspond to a sent proposal and each proposal to satisfy the phase-one
safe-value rule.

`Spec` is `Init /\ [][Next]_vars` with weak fairness for every `Phase1a(b)`,
every acceptor's `Phase1b(a)` and `Phase2b(a)`, every `Phase2a(b)`, and every
`Learn(v)`. `Liveness` requires every chosen value eventually to be learned.
The fairness does not claim that a proposal is inevitably chosen in the
presence of competing proposers.

`StateConstraint` restricts every ballot-valued field to the declared bounded
ballot domain.

## Observable interface and deliverables

Keep every required variable, action signature, and operator exactly as listed
in `task.yaml`. Auxiliary state is allowed and is projected away.

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Both direct TLA+
and PlusCal are supported; PlusCal submissions are translated before scoring.
