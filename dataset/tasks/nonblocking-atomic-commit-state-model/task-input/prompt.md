# Natural-language formalization task

## Model

Model non-blocking atomic commitment with one coordinator and finite
`participants`, using asynchronous communication and a simple broadcast that
may be interrupted by failure. Each participant initially has a fixed yes/no
vote. Failure detection is abstract and exact.

## State

`V2` maps each participant to a record with these fields:

- `"vote"`: its vote, `yes` or `no`;
- `"alive"` and `"faulty"`: its alive and faulty flags, both Booleans;
- `"decision"`: its decision, `undecided`, `commit`, or `abort`; and
- `"voteSent"`: a Boolean that says whether its vote was sent.

`V1` is the coordinator record with these fields:

- `"request"`: a function from participants to Booleans, the vote-request
  flags;
- `"vote"`: a function from participants to `waiting`, `yes`, or `no`, the
  received votes;
- `"broadcast"`: a function from participants to `commit`, `abort`, or
  `notsent`, the broadcast outcome;
- `"decision"`: its decision, `commit`, `abort`, or `undecided`; and
- `"alive"` and `"faulty"`: its alive and faulty flags, both Booleans.

Initially everyone is alive and nonfaulty, no request, vote, or decision
message has been sent, and all decisions are undecided. Each received-vote
entry is initially `waiting`, and each broadcast entry is initially `notsent`.

## Communication

The coordinator requests votes individually, then receives sent votes in any
order. Its final decision is broadcast separately to each participant, so a
coordinator crash may leave only a subset informed. Message delay is implicit
in action scheduling.

## Transitions

- Request every participant's vote; a live requested participant may send it.
- Once every vote is recorded, commit iff all votes are yes; otherwise abort.
  If a requested participant dies before sending, the coordinator may detect
  that fault and abort.
- A participant voting no may abort unilaterally. If the coordinator dies
  before requesting it, a participant may abort on that timeout.
- An undecided participant adopts a decision broadcast to it.
- Coordinator and participants may crash permanently. Crash actions are
  outside fairness.

## Faults

At most the source transition rules constrain failures; multiple components
may crash. There is no recovery. Simple broadcast can stop partway through,
so the protocol is deliberately not guaranteed to terminate.

## Fairness

Weakly fairly schedule live participant progress and the coordinator's
non-crash progress. Do not make death transitions fair. The behavior
specification includes these conditions.

## Properties

Preserve the type invariant. The agreement property forbids conflicting
participant decisions. The commit-validity property requires unanimous yes
votes for commit. The abort-validity property permits abort only after a no
vote or a participant or coordinator fault. `O1` is the step form of decision
stability. The other fault and vote stability properties also hold. The
conditional liveness property holds. Simple broadcast intentionally does not
guarantee eventual decision or fault for every participant. `O2` is the set of
all permutations of `participants`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `abort`, `commit`, `no`, `notsent`, `participants`, `undecided`, `waiting`, `yes`
- Variables: `V1`, `V2`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
