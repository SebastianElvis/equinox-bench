# Natural-language formalization task

## Model

Model a nonblocking atomic-commit protocol with one coordinator and a finite
set `participants`. Each participant begins with a fixed yes/no vote. Failure
detection is abstract and immediate; communication is asynchronous. Reliable
decision broadcast is implemented by requiring a recipient to forward a
predecision to every participant before making it its local decision.

## State

For each participant, record its vote, alive and faulty flags, final decision,
whether it sent its vote, and a per-destination forwarding map whose values
are not-sent, commit, or abort. For the coordinator, record per-participant
vote-request flags, received votes, per-participant decision broadcasts, its
decision, and alive/faulty flags. Initially everyone is alive and nonfaulty,
participants are undecided with unsent votes and empty forwarding maps, and
the coordinator is undecided with no requests, votes, or broadcasts.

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

`SpecNB` combines these actions with stuttering.

## Faults

Processes crash-stop and never recover. Crash actions are outside fairness.
The reliable-forwarding discipline, rather than reliable primitive channels,
provides nonblocking decision dissemination.

## Fairness

For each participant require weak fairness of its noncrash protocol actions,
quantified over forwarding peers. Require weak fairness of the coordinator's
noncrash protocol actions.

## Properties

Atomic-commit safety requires agreement (`AC1`), commit only after all yes
votes (`AC2`), abort only after a no vote or some process fault (`AC3_1`), and
stable final decisions (`AC4_alt`). Liveness requires eventual global
decision or a fault (`AC3_2`) and eventual decision-or-fault for every
participant (`AC5`). Also expose the type invariant `TypeInvNB`.

## Observable Interface

Expose the following names exactly:

- Constants: `participants`, `yes`, `no`, `undecided`, `commit`, `abort`,
  `waiting`, `notsent`
- Variables: `participant`, `coordinator`
- Required operators: `InitNB`, `progNNB`, `SpecNB`, `TypeInvNB`, `AC1`,
  `AC2`, `AC3_1`, `AC3_2`, `AC4_alt`, `AC5`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the complete state-machine comments in the pinned
[nonblocking atomic-commit module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/acp/ACP_NB.tla)
and its
[base protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/acp/ACP_SB.tla).
