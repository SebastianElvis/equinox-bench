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
message has been sent, and all decisions are undecided. Each participant
initially has either vote, so every combination of initial votes is possible. Each received-vote
entry is initially `waiting`, and each broadcast entry is initially `notsent`.

## Communication

The coordinator requests votes individually, then receives sent votes in any
order. Its final decision is broadcast separately to each participant, so a
coordinator crash may leave only a subset informed. Message delay is implicit
in action scheduling.

## Transitions

Each step changes one field of one record unless it states otherwise.

- A live coordinator requests the vote of a participant that it has not yet
  requested. It sets the request flag of that participant to `TRUE`.
- A live participant whose request flag is `TRUE` sends its vote. It sets its
  `"voteSent"` flag to `TRUE`. This step does not require the participant to
  be undecided.
- The coordinator records the sent vote of participant `i` only when all of
  these conditions hold: the coordinator is alive and undecided, it has
  requested the vote of every participant, its received-vote entry for `i`
  is `waiting`, and `i` has sent its vote. It sets that entry to the vote of
  `i`.
- The coordinator detects a fault of participant `i` and decides abort only
  when all of these conditions hold: the coordinator is alive and undecided,
  it has requested the vote of every participant, its received-vote entry for
  `i` is still `waiting`, and `i` is dead and has not sent its vote.
- A live, undecided coordinator whose received-vote entries are all `yes` or
  `no` decides. It decides commit if all entries are `yes`. Otherwise, it
  decides abort.
- A live coordinator that has decided sends its decision to a participant
  whose broadcast entry is `notsent`. It sets that entry to its decision.
- A live, undecided participant whose vote is `no` aborts unilaterally only
  after it has sent its vote.
- A live, undecided participant aborts on timeout when the coordinator is dead
  and the request flag of that participant is `FALSE`.
- A live, undecided participant whose broadcast entry is not `notsent` adopts
  that broadcast entry as its decision.
- A live coordinator or a live participant may crash permanently. A crash
  sets its `"alive"` flag to `FALSE` and its `"faulty"` flag to `TRUE` in one
  step. Crash actions are outside fairness.

## Faults

At most the source transition rules constrain failures; multiple components
may crash. There is no recovery. Simple broadcast can stop partway through,
so the protocol is deliberately not guaranteed to terminate.

## Fairness

Apply one weak fairness condition to each participant. It covers the
non-crash steps of that participant. Apply one more weak fairness condition
to all non-crash coordinator steps together. Do not make death transitions fair. The behavior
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
