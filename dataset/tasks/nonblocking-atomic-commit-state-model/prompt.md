# Natural-language formalization task

## Model

Model non-blocking atomic commitment with one coordinator and finite
`participants`, using asynchronous communication and a simple broadcast that
may be interrupted by failure. Each participant initially has a fixed yes/no
vote. Failure detection is abstract and exact.

## State

Each participant records vote, alive/faulty flags, decision, and whether its
vote was sent. The coordinator records per-participant vote-request flags,
received votes, per-participant broadcast outcome, its decision, and
alive/faulty flags. Initially everyone is alive and nonfaulty, no request,
vote, or decision message has been sent, and all decisions are undecided.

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
non-crash progress. Do not make death transitions fair. `Spec` includes these
conditions.

## Properties

Expose `TypeInv`. `AC1` forbids conflicting participant decisions. `AC2`
requires unanimous yes votes for commit. `AC3_1` permits abort only after a no
vote or a participant/coordinator fault. Decisions and faults are stable.
`AC3_2` captures the conditional liveness result; `AC5` is intentionally not
guaranteed by simple broadcast.

## Observable Interface

- Constants: `participants, yes, no, undecided, commit, abort, waiting,
  notsent`
- Variables: `participant, coordinator`
- Required operators: `Init, Spec, TypeInv, AC1, AC2, AC3_1, AC3_2, AC4,
  AC5, FaultyStable, VoteStable`
- Required actions: `request(i), getVote(i), detectFault(i), makeDecision,
  coordBroadcast(i), coordDie, sendVote(i), abortOnVote(i),
  abortOnTimeoutRequest(i), decide(i), parDie(i), progN`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/acp/ACP_SB.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/acp/README.md
