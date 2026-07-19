# MultiPaxos replicated log

Write an executable TLA+ or PlusCal specification of bounded MultiPaxos for a
replicated command log. This is not single-decree Paxos with a cosmetic slot
field: one successful phase one activates a leader ballot across every slot,
the leader may then issue phase-two proposals for several slots, and a later
leader must recover the highest prior vote independently in each slot.

## Model

`Acceptor`, `Leader`, and `Command` are finite nonempty sets. Ballots are
`0..MaxBallot`; slots are `1..MaxSlot`. `None` is not a command. `Quorum` is
nonempty, contains only subsets of `Acceptor`, and every two quorums
intersect. `ballotOwner[b]` assigns exactly one leader to each ballot. The
complete assignment is chosen once in `Init` and never changes.

Messages are persistent sets. This models arbitrary delay, loss, and
duplication: a sent message remains available for a later receive, and
re-sending an identical message is observationally idempotent. Processes may
stop. Safety is unconditional; the stated liveness relies on the weak
fairness assumptions below, corresponding to a nonfaulty active leader,
acceptor quorum, and learner/application path.

The public type aliases are exact TLA+ definitions:

- `Ballot == 0..MaxBallot`;
- `Slot == 1..MaxSlot`;
- `MaybeBallot == {-1} \cup Ballot`;
- `MaybeCommand == Command \cup {None}`;
- `LeaderBallotRecord == [leader : Leader, bal : Ballot]`;
- `ReportRecord == [acc : Acceptor, bal : Ballot, slot : Slot,
  voteBal : MaybeBallot, voteCmd : MaybeCommand]`;
- `ProposalRecord == [leader : Leader, bal : Ballot, slot : Slot,
  cmd : Command]`; and
- `VoteRecord == [acc : Acceptor, bal : Ballot, slot : Slot, cmd : Command]`.

`None` is the supplied model value, not the string `"None"`.

The aliases above expose these exact record schemas:

- leader-ballot: `leader`, `bal`;
- report: `acc`, `bal`, `slot`, `voteBal`, `voteCmd`;
- phase-two proposal: `leader`, `bal`, `slot`, `cmd`;
- vote: `acc`, `bal`, `slot`, `cmd`.

## Initial state

`proposed`, all message sets, `active`, `phase2a`, `votes`, and `applied` are
empty. Every `maxBallot[a]` is `-1`; every `learned[s]` is `None`.
`ballotOwner` is any function from the bounded ballots to `Leader`.

## Transitions

`Propose(c)` adds one client command.

`Phase1a(l,b)` sends a leader-ballot message exactly once, only when
`ballotOwner[b] = l`.

`Phase1b(a,b)` consumes a sent phase-one request for `b` strictly above
`maxBallot[a]`, raises the acceptor promise, and atomically adds one report
for every slot. For a slot with prior votes, its report contains the command
from the acceptor's highest prior ballot; otherwise it contains `-1` and
`None`.

`Activate(l,b)` adds the leader-ballot record to `active` exactly once after
one quorum has supplied a report for every slot at `b`.

`Phase2a(l,b,s)` requires active ballot `b`, its assigned leader, and no prior
phase-two proposal for the same `(b,s)`. If the activating quorum reported no
prior vote for slot `s`, the leader may use any submitted command. Otherwise
it must use the command attached to the highest `voteBal` reported for that
slot by the quorum. This choice is per slot: recovering slot 1 must not
dictate the command for slot 2. A ballot is conservative because there is at
most one phase-two proposal for each `(b,s)`.

`Phase2b(a,s)` chooses a sent proposal for slot `s` whose ballot equals
`maxBallot[a]`. The acceptor must not already have voted in that slot and
ballot. It adds the corresponding vote. Votes in older ballots remain
persistent and are used by later phase one.

`Learn(s)` sets `learned[s]` to a command only when a quorum voted for that
same command in the same ballot. A learned slot never changes.

`Apply` is enabled only for slot `Len(applied)+1`, within the finite slot
bound, when that slot is learned. It appends exactly that command. Thus
learning may be out of order but application is a contiguous slot prefix.

## Properties and fairness

`TypeOK` checks all constants, record schemas, ballot/slot bounds, quorum
intersection, and the relationship between `applied` and `MaxSlot`.

`Safety` includes `TypeOK`, per-slot agreement across all ballots, learned
values being chosen, every phase-two proposal satisfying the phase-one
highest-prior-vote rule, vote/proposal correspondence, and `applied` being
exactly the learned chosen prefix from slot 1 with no gaps or reordering.

`Spec` is `Init /\ [][Next]_vars` with weak fairness for every declared
action instance. This does not assert that arbitrary competing lower ballots
make progress forever. At the maximum finite ballot, once its leader starts
and commands exist, the nonfaulty-quorum abstraction permits progress.

`Liveness` requires every chosen slot eventually to be learned and every
contiguous learned prefix eventually to be applied. It does not require an
unsubmitted command to appear or an unchosen proposal to become chosen.

`StateConstraint` keeps all ballots and slots inside the finite bounds.

## Observable interface and deliverables

Keep every required variable, action signature, and operator in `task.yaml`.
Auxiliary state is allowed and projected away. Submit `Solution.tla`,
`Solution.cfg`, `submission.json`, and optional local helper modules.
Direct TLA+ and PlusCal are both supported.
