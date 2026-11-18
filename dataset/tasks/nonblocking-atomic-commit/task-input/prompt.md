# Natural-language formalization task

## Model

Model a nonblocking atomic-commit protocol with one coordinator and a finite
set `participants`. Each participant begins with a fixed yes/no vote. Failure
detection is abstract and immediate; communication is asynchronous. Reliable
decision broadcast is implemented by requiring a recipient to forward a
predecision to every participant before making it its local decision.

## State

`V2` maps each participant to its vote, alive and faulty flags, final decision,
vote-sent flag, and per-destination forwarding map. Each forwarding value is
not-sent, commit, or abort. `V1` records the coordinator's per-participant
vote-request flags, received votes, per-participant decision broadcasts,
decision, and alive and faulty flags. Initially everyone is alive and
nonfaulty. Participants are undecided with unsent votes and all forwarding
entries not-sent. The coordinator is undecided with no requests, votes, or
broadcasts.

Each participant entry of `V2` is a record with fields `"vote"`, `"alive"`,
`"decision"`, `"faulty"`, `"voteSent"`, and `"forward"`. `"vote"` is `yes` or
`no`. `"alive"`, `"faulty"`, and `"voteSent"` are Booleans. `"voteSent"` is
true after the participant sends its vote. `"decision"` is `undecided`,
`commit`, or `abort`. `"forward"` maps each participant to `notsent`,
`commit`, or `abort`; its entry for the participant itself is the
predecision slot. `V1` is a record with fields `"request"`, `"vote"`,
`"broadcast"`, `"decision"`, `"alive"`, and `"faulty"`. `"request"` maps each
participant to a Boolean. `"vote"` maps each participant to `waiting`, `yes`,
or `no`. `"broadcast"` maps each participant to `commit`, `abort`, or
`notsent`.

## Communication

Requests, votes, and coordinator decisions are represented by sender/receiver
state fields. A participant that has a predecision in its own forwarding slot
copies it into each other participant's destination slot. A receiver may copy
a forwarded decision addressed to it into its own forwarding slot. No
participant makes that predecision final until it has forwarded it to every
participant.

## Transitions

- The live coordinator sends vote requests; a requested live participant
  marks its vote sent.
- After requests have gone to all participants, the live undecided
  coordinator records sent votes. If a requested participant died before
  sending, the coordinator may abort. Once all votes are recorded, it commits
  iff all are yes, otherwise aborts.
- The live decided coordinator sends its decision separately to participants.
- A live undecided participant voting no may abort after sending its vote. It
  may also abort if the coordinator died before requesting its vote.
- A live participant may receive a coordinator decision into its own
  predecision slot, or receive a peer's forwarded predecision there, provided
  that slot is still empty.
- A live participant with a predecision forwards it to each not-yet-forwarded
  peer, and may make it final only after all destination slots are filled.
- A live undecided participant may abort on timeout after coordinator failure
  only when no live participant received a coordinator decision and no dead
  participant forwarded a decision to a live participant.
- Any participant or the coordinator may die and become permanently faulty.

The behavior specification combines these actions with stuttering.

## Faults

Processes crash-stop and never recover. Crash actions are outside fairness.
The reliable-forwarding discipline, rather than reliable primitive channels,
provides nonblocking decision dissemination.

## Fairness

For each participant require weak fairness of its noncrash protocol actions,
quantified over forwarding peers. Require weak fairness of the coordinator's
noncrash protocol actions.

## Properties

Atomic-commit safety requires agreement. It permits commit only after all yes
votes. It permits abort only after a no vote or a process fault. `O1` requires
stable final decisions. Liveness requires an eventual global decision or a
fault. It also requires an eventual decision or fault for every participant.
Also preserve the type invariant. `O2` is the set of all permutations of
`participants`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `abort`, `commit`, `no`, `notsent`, `participants`, `undecided`, `waiting`, `yes`
- Variables: `V1`, `V2`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
