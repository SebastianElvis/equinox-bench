# Natural-language formalization task

## Model

Model one height of Tendermint consensus with correct validators `Corr`,
Byzantine validators `Faulty`, `N` total validators, a Byzantine bound `T`,
finite valid and invalid value sets, finitely many rounds through `MaxRound`,
and a designated proposer per round. Assume the two validator sets contain
`N` processes and use thresholds `T+1` and `2*T+1`.

## State

For every correct process record its round, protocol step, decision, locked
value and round, and latest valid value and round. Keep round-indexed sets of
proposal, prevote, and precommit messages. Separately accumulate the precise
messages used as transition evidence and record the last action.

Initially every correct process is in round zero at PROPOSE with no decision,
lock, or valid value. Byzantine proposal and vote messages may already be
present, but each must be stored under its own round. Evidence is initially
empty.

## Communication

Proposal messages identify source, round, value, and valid round. Votes
identify source, round, and either a value identifier or nil. Correct
broadcast only adds the specified message to that round's set. Byzantine
messages may equivocate, propose invalid values, or appear without protocol
justification. Thresholds count distinct senders, not message cardinality.

## Transitions

- The round proposer may broadcast a valid fresh value or its remembered valid
  value.
- A correct process prevotes a fresh proposal only if it is valid and
  compatible with its lock; otherwise it prevotes nil.
- A proposal justified by `2*T+1` earlier prevotes may be prevoted when its
  valid round is at least the process's lock round or its value matches the
  lock.
- On `2*T+1` current-round prevotes for a proposed valid value, a process
  locks that value, precommits it, and records it as valid. A quorum of mixed
  prevotes, or a quorum for nil, causes a nil precommit.
- On `2*T+1` precommits for a proposed valid value, a process decides and
  stops participating.
- A quorum of any precommits advances to the next round. A process may also
  catch up to a higher round after seeing messages from at least `T+1`
  distinct senders there.
- Proposal timeout causes a non-proposer to prevote nil.

Every correct transition records all messages it relied on in the evidence
sets.

## Faults

Faulty validators may double-propose, double-vote, vote for invalid values,
and forget prior locks. Correct validators follow the state machine. The model
does not punish omission or delay because those are indistinguishable from
asynchrony.

## Fairness

This is a finite safety model. No fairness or termination guarantee is
imposed, and a run may deadlock after all correct processes decide.

## Properties

`Agreement` requires any two correct non-nil decisions to match. `Validity`
requires every correct decision to be valid. `EquivocationBy(p)` detects
conflicting signed messages by `p`; `AmnesiaBy(p)` detects evidence that `p`
voted contrary to a prior lock. `Accountability` requires either agreement or
a detectable nonempty subset of faulty validators whose evidence explains the
fork.

## Observable Interface

- Constants: `Corr, Faulty, N, T, ValidValues, InvalidValues, MaxRound,
  Proposer`
- Variables: `round, step, decision, lockedValue, lockedRound, validValue,
  validRound, msgsPropose, msgsPrevote, msgsPrecommit, evidencePropose,
  evidencePrevote, evidencePrecommit, action`
- Required operators: `Init, Next, Agreement, Validity, Accountability,
  EquivocationBy(p), AmnesiaBy(p)`
- Required actions: `InsertProposal(p), UponProposalInPropose(p),
  UponProposalInProposeAndPrevote(p), UponQuorumOfPrevotesAny(p),
  UponProposalInPrevoteOrCommitAndPrevote(p),
  UponQuorumOfPrecommitsAny(p), UponProposalInPrecommitNoDecision(p),
  OnTimeoutPropose(p), OnQuorumOfNilPrevotes(p), OnRoundCatchup(p)`

Names and parameter order are exact. Auxiliary state is allowed.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine and
observable interface.

## Source record
Reconstructed from CometBFT's pinned Tendermint fork-accountability model and
design document:

- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/accountability/TendermintAcc_004_draft.tla
- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/accountability/README.md
