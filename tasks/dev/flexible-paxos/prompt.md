# Flexible Paxos with asymmetric quorum families

Write an executable TLA+ or PlusCal specification of one-decree Flexible
Paxos. The protocol uses different quorum families in phase one and phase two.
Safety requires every phase-one quorum to intersect every phase-two quorum.
It does **not** require two phase-one quorums to intersect one another, nor
two phase-two quorums to intersect one another.

## Model

`Acceptor` and `Value` are finite nonempty sets. Ballots are the integers from
zero through `MaxBallot`. `None` is not a value.

`Phase1Quorum` and `Phase2Quorum` are nonempty families containing only
subsets of `Acceptor`. Every member of `Phase1Quorum` intersects every member
of `Phase2Quorum`. Make no within-family intersection assumption. The supplied
finite scopes deliberately include internally disjoint legal quorums.

Messages and votes are persistent sets. This represents arbitrary delay,
loss, and idempotent duplicate delivery. Acceptor identity is non-Byzantine.
Safety must hold with indefinite stuttering. The explicit weak fairness below
selects a nonfaulty progress path; it is not a crash detector.

Use these exact record fields:

- promise: `acc`, `bal`, `prevBal`, `prevVal`;
- accept request: `bal`, `val`;
- vote: `acc`, `bal`, `val`.

The public representation is exact. Define:

- `Ballot == 0..MaxBallot`;
- `MaybeBallot == {-1} \cup Ballot`;
- `MaybeValue == Value \cup {None}`;
- `PromiseRecord == [acc : Acceptor, bal : Ballot,
  prevBal : MaybeBallot, prevVal : MaybeValue]`;
- `RequestRecord == [bal : Ballot, val : Value]`; and
- `VoteRecord == [acc : Acceptor, bal : Ballot, val : Value]`.

`None` is the supplied model value, not the string `"None"`. The record field
names above and all six public aliases are mandatory; equivalent informal
descriptions are not part of the contract.

## State

Initially `proposed`, `prepareReq`, `promises`, `acceptReq`, `votes`, and
`learned` are empty. Each acceptor's `maxPromised` is `-1`.

## Transitions

`Propose(v)` records a client value exactly once.

`Prepare(b)` sends one phase-one request for ballot `b` exactly once.

`Promise(a,b)` requires a sent prepare whose ballot is strictly greater than
the acceptor's current maximum. It raises the maximum and atomically reports
that acceptor's highest persisted prior vote, or `-1` and `None` if no prior
vote exists.

`AcceptRequest(b)` waits for promises from every acceptor in one
`Phase1Quorum`. Among those reports, find the highest reported prior ballot.
If none exists, the coordinator may choose any submitted value. Otherwise it
must carry forward the value reported at that highest ballot. Exactly one
accept request may be sent in a ballot. Reports from different phase-one
quorums may not be mixed to fabricate coverage.

`Accept(a,b)` requires the request for ballot `b`, rejects a ballot below the
acceptor's maximum, raises that maximum, and persists exactly one vote by that
acceptor in that ballot.

`Learn(v)` records `v` exactly once only when every member of one
`Phase2Quorum` voted for `v` in the same ballot. Votes from different ballots
or values may not be combined.

## Faults, fairness, and properties

`TypeOK` checks all constant assumptions, record schemas, bounds, and
observable state types. `Safety` includes `TypeOK`, agreement, learned-value
justification, safe phase-two requests, request/vote correspondence, and
uniqueness of votes and requests.

`Spec` combines `Init`, the stuttering-closed `Next`, and weak fairness for
every declared action instance. `Liveness` requires each chosen value
eventually to be learned. This makes only an already-certified decision
progress obligation; it does not claim that a client request is eventually
chosen in executions where the environment or quorum participants stop.

`StateConstraint` keeps ballots in the finite scope.

## Observable interface and deliverables

Keep every variable, action signature, and required operator named in
`task.yaml`. Auxiliary state and helper operators are allowed and projected
away. Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and optional
local helper modules. Direct TLA+ and PlusCal are both supported.
