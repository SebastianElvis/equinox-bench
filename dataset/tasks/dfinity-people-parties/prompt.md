# Natural-language formalization task

## Model

Model ordered `PARTICIPANTS` joining a coordinated party through a canister.
Each pair establishes audio independently; video connection proceeds in
rounds whose prover is determined by participant order.

## State

`canister_history` is an append-only sequence of canister states from
uninitialized, initialized/active rounds, to finished. `participant` records
each participant's last observed canister version, audio/video connection
state, and votes. `network` records pairwise negotiation messages.

## Communication

Audio/video negotiation is asynchronous and can be lost after establishment;
participants detect loss separately. Participants poll versioned canister
state and submit votes.

## Transitions

Participants refresh, negotiate and establish audio, lose/detect audio, and
finish initial setup. The canister updates round/votes and finishes when the
round protocol completes. In each video round the designated prover
negotiates with peers; peers may reject or establish; either side may lose
and detect the connection. Polling exposes new canister versions and voting
advances the round.

## Faults

Connections may be lost nondeterministically. Processes do not crash and the
canister history is durable.

## Fairness

Per-participant video specs and `Audio_Stability_Spec` apply the source
fairness conditions to relevant negotiation, polling, and loss-detection
actions.

## Properties

Require no self-connection, no overly early messages, all-or-none initiation,
one inbound connection, proper audio initiation, per-participant eventual
stable video, and eventual stable audio. Retain the source deliberate
`Canister_Cant_Finish_Inv`, `Parties_Cant_Finish_Inv`, and
`Parties_Cant_Connect_Inv` diagnostics.

## Observable Interface

Expose source constants and variables `canister_history`, `participant`,
`network`; every named audio/video/canister transition, including
`Refresh_Connection`, negotiation/establish/loss/detect actions, `Finish`,
`Update_Round`, `Update_Votes`, `Finish_Party`, `Poll_Canister`, `Vote`,
`Init`, `Next`; every fairness/spec and Properties operator.

## Deliverables

Write executable `Solution.tla`, retaining versioned canister reads.

## Source record
Grounded in DFINITY's pinned [people-parties coordination model](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/people-parties/Connections.tla).
