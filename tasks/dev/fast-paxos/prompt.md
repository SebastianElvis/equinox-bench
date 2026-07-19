# Fast Paxos with collision recovery

Write an executable TLA+ or PlusCal specification of one-decree Fast Paxos.
Clients may send values directly to acceptors in designated fast ballots.
Conflicting fast votes may leave no value chosen, after which a coordinator
uses a higher classic ballot to recover without overwriting a value that
could already have been chosen.

## Model

`Acceptor` and `Value` are finite nonempty sets. Ballots are the integers from
zero through `MaxBallot`. `FastBallot` is exactly the singleton containing
ballot zero; every higher ballot is classic. This task models one initial
fast attempt followed by any required classic recovery. `None` is not a
value.

`ClassicQuorum` and `FastQuorum` contain only subsets of `Acceptor`. Classic
quorums intersect each other and every fast quorum. In addition, every
classic quorum intersects every pair of fast quorums, and every three fast
quorums intersect. These are assumptions on supplied constants, not
properties to synthesize by choosing convenient quorums.

Messages and votes are persistent sets. This abstracts arbitrary delay,
loss, and duplicate delivery: an identical resend has no new observable
effect, but a sent record remains available. Safety does not depend on
fairness. Progress assumes the explicitly weakly fair nonfaulty actions
below; crashes are otherwise represented by indefinite stuttering.

Use these exact record fields:

- vote: `acc`, `bal`, `val`;
- promise: `acc`, `bal`, `prevBal`, `prevVal`;
- classic request: `bal`, `val`.

Expose the following exact public type aliases:

- `Ballot == 0..MaxBallot`;
- `ClassicBallot == Ballot \ FastBallot`;
- `VoteRecord == [acc : Acceptor, bal : Ballot, val : Value]`;
- `PromiseRecord == [acc : Acceptor, bal : ClassicBallot,
  prevBal : {-1} \cup Ballot, prevVal : Value \cup {None}]`; and
- `ClassicRequestRecord == [bal : ClassicBallot, val : Value]`.

The exact observable variable types are:

| Variable | Exact TLA+ type |
|---|---|
| `proposed` | `SUBSET Value` |
| `fastStarted` | `SUBSET FastBallot` |
| `prepareReq` | `SUBSET ClassicBallot` |
| `maxPromised` | `[Acceptor -> ({-1} \cup Ballot)]` |
| `votes` | `SUBSET VoteRecord` |
| `promises` | `SUBSET PromiseRecord` |
| `classicReq` | `SUBSET ClassicRequestRecord` |
| `learned` | `SUBSET Value` |

## Initial state

All observable sets are empty. Every acceptor's `maxPromised` is `-1`.

## Transitions

`Submit(v)` adds one client value exactly once.

`StartFast(b)` opens a designated fast ballot exactly once. It does not run
classic phase one.

`FastVote(a,b,v)` requires an open fast ballot, a submitted value, and a
ballot not below the acceptor's maximum promise. The acceptor raises its
maximum to the ballot and persists exactly one vote for that ballot. Different
acceptors may vote for different values; that is a collision, not a model
error.

`Prepare(b)` starts a classic ballot exactly once.

`Promise(a,b)` requires a sent prepare strictly above the acceptor's maximum.
It raises that maximum and atomically reports the acceptor's highest persisted
prior vote, or `-1` and `None` if it has none.

`Recover(b)` waits for promises from every member of one classic quorum. Let
`h` be the highest prior ballot reported by that quorum.

- If no prior vote was reported, the coordinator may select any submitted
  value.
- If `h` is classic, the value reported at `h` is mandatory.
- If `h` is fast, a value is potentially chosen exactly when some fast quorum
  has every acceptor in its intersection with the reporting classic quorum
  report that value at `h`. If one or more values satisfy this test, recovery
  must select one of them. The quorum-intersection assumptions ensure that
  two different values cannot both require incompatible recovery. If no value
  satisfies the test, the collision is free and any submitted value may be
  selected.

Only one classic request may be sent in a ballot. Notice that ordinary
majority-of-replies is not the recovery rule.

`ClassicVote(a,b)` persists one vote for the sent classic request when the
ballot is not below the acceptor's maximum, and raises the maximum to it.

`Learn(v)` adds `v` exactly once when one fast quorum voted for `v` in one
fast ballot, or one classic quorum voted for `v` in one classic ballot.
Votes from different ballots cannot be combined.

## Properties and fairness

`TypeOK` checks all constant assumptions, the exact public aliases and record
schemas above, bounds, and observable variable types.

`Safety` includes `TypeOK`, agreement across fast and classic ballots, every
learned value being chosen, every classic request obeying the recovery rule,
vote/request correspondence, one vote per acceptor and ballot, and one
classic request per ballot.

`Spec` combines the initial state, the stuttering-closed next-state relation,
and weak fairness for every declared action instance. The fairness assumption
describes the selected nonfaulty path; it does not make safety depend on
message delivery or require a particular client value to win a collision.

`Liveness` requires every chosen value eventually to be learned.

`StateConstraint` keeps all ballots inside the finite scope.

## Observable interface and deliverables

Keep every variable, action signature, and required operator named in
`task.yaml`. Auxiliary state and helper operators are allowed and are
projected away. Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and
optional local helper modules. Direct TLA+ and PlusCal are both supported.
