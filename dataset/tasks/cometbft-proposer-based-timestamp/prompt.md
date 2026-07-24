# Natural-language formalization task

## Model

Model one height of Tendermint consensus augmented with proposer-based block
timestamps. Correct and Byzantine validator sets have total size `N`, with
fault bound `T`, bounded rounds, valid and invalid values, and a proposer per
round. Time ranges from `MinTimestamp` through `MaxTimestamp`; correct clocks
differ by at most `Precision`, and correct proposals arrive within `Delay`.
`PreloadAllFaultyMsgs` selects whether Byzantine messages exist initially;
`N_GEN` bounds their incremental generation.

## State

For every correct validator record round, protocol step, decision, locked and
valid value/round. A proposal carries value, timestamp, and original round.
Record each correct local clock and real time; round-indexed proposal, prevote,
and precommit sets; transition evidence; the last action; proposal reception
times; and the earliest local time at which any validator began each round.

Initially validators are in round zero without decisions or locks, clocks are
synchronized within `Precision`, and real time is bounded. Byzantine messages
are either preloaded or generated later, according to the modeling flag.

## Communication

Correct proposers timestamp newly created values from their local clocks.
Reproposed values retain their original timestamp and round. Receiving a
proposal records local reception time. A proposal is timely when its timestamp
is no more than `Precision` in the receiver's future and no more than
`Delay+Precision` in its past. Byzantine validators may equivocate and use
arbitrary bounded proposals.

## Transitions

- Advance real time monotonically and keep correct local clocks synchronized.
- A round proposer broadcasts either a fresh valid proposal or its remembered
  valid proposal. Non-proposers receive proposals separately.
- A correct validator prevotes a fresh proposal only when valid, lock
  compatible, and timely. A proposal justified by `2*T+1` earlier prevotes may
  be reproposed without another timeliness test.
- `2*T+1` current-round prevotes lock the proposal, update the valid value, and
  cause a precommit. Quorums without an acceptable proposal cause nil
  precommits.
- `2*T+1` matching precommits decide the complete proposal and round.
  A quorum of any precommits advances the round; `T+1` messages in a higher
  round permit catch-up.
- Byzantine broadcast, clock advance, and one correct validator's message
  processing are alternative `Next` steps.

## Faults

Byzantine validators may equivocate, send invalid proposals, and disregard
clock or locking rules. Correct-validator timing assumptions apply only while
the configured delay and precision bounds hold.

## Fairness

The bounded source model has no explicit fairness. `TimeLiveness` is a
diagnostic implication about decisions under a correct proposer and timing
assumptions, not an unconditional progress guarantee.

## Properties

Correct non-nil decisions agree on value, decide a valid value, and carry a
timestamp below the maximum bound. Under a correct proposer, bounded delay,
and synchronized clocks, the decided time must lie within the source's
proposer-time envelope. Expose the combined inductive invariant `Inv`.

## Observable Interface

- Constants: `Corr, Faulty, N, T, ValidValues, InvalidValues, MaxRound,
  Proposer, MaxTimestamp, MinTimestamp, Delay, Precision,
  PreloadAllFaultyMsgs, N_GEN`
- Variables: `round, step, decision, lockedValue, lockedRound, validValue,
  validRound, localClock, realTime, msgsPropose, msgsPrevote, msgsPrecommit,
  evidence, action, proposalReceptionTime, beginRound`
- Required operators: `Init, Next, AgreementOnValue, ConsensusValidValue,
  ConsensusTimeValid, TimeLiveness, Inv`
- Required actions: `FaultyBroadcast, InsertProposal(p), ReceiveProposal(p),
  UponProposalInPropose(p), UponProposalInProposeAndPrevote(p),
  UponQuorumOfPrevotesAny(p),
  UponProposalInPrevoteOrCommitAndPrevote(p),
  UponQuorumOfPrecommitsAny(p), UponProposalInPrecommitNoDecision(p),
  OnTimeoutPropose(p), OnQuorumOfNilPrevotes(p), OnRoundCatchup(p),
  AdvanceRealTime, MessageProcessing(p)`

Names and parameter order are exact. Auxiliary state is allowed.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine and
observable interface.

## Source record
Reconstructed from CometBFT's pinned PBTS implementation model and protocol
documentation:

- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/consensus/proposer-based-timestamp/tla/TendermintPBT.tla
- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/consensus/proposer-based-timestamp/README.md
