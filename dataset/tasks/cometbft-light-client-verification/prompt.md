# Natural-language formalization task

## Model

Model a CometBFT light client verifying a target header from a socially trusted
header. Parameters give trusted and target heights, trusting period, assumed
and actual clock drift, peer correctness, faulty-validator ratio, and the
universe of validator identities. Generate a reference blockchain through one
height beyond the target.

## State

Record the reference chain, reference clock, and faulty validators. The light
client records its local clock, phase, next height, probe count, fetched light
blocks and their statuses, and latest verified block. Monitoring state records
the previous verified and current blocks, previous local clock, and previous
verification verdict.

Initially the trusted block is copied from the reference chain and marked
verified; it is both the latest verified block and the only light-store entry.
The client is working toward the target.

## Communication

A correct primary returns the reference light block and matching commit. A
faulty primary may return any block allowed by modeled signatures. A fetched
block is stored as unverified before validation.

## Transitions

- While working, choose a schedulable height between the latest verified and
  target heights. Direct verification may try the target; failed non-adjacent
  verification schedules an intermediate height, implementing bisection.
- Validate header time and trusting-period constraints, adjacent validator-set
  continuity, commit signatures, full current-validator quorum, and sufficient
  overlap with the trusted validator set for a non-adjacent jump.
- A successful check marks the block verified and advances
  `latestVerified`. Failure marks it failed or schedules another height as
  appropriate.
- Reaching and verifying the target finishes successfully. Expiry or an
  unrecoverable validation failure finishes with failure.
- Every protocol step advances the reference clock and chooses a client clock
  inside the actual drift envelope; the model need not make the client clock
  monotone.

## Faults

Faulty validators can sign adversarial headers within the digital-signature
model. A faulty primary may return such blocks. Once a validator is faulty it
stays faulty under that identity. Guarantees depend on the configured faulty
ratio and the relationship between assumed and actual clock drift.

## Fairness

The source is a bounded safety and termination-state model without an explicit
fairness condition.

## Properties

`TypeOK` constrains client state and light-store types. On success the target
must be verified. `CorrectnessInv` requires every verified header to equal the
reference chain. A successful store must provide a chain of trust between
verified headers or explicitly rely on an expired predecessor. Success may
contain no failed block. The prompt must also expose the source's local and
global success conditions and precision condition so drift-sensitive failures
remain observable.

## Observable Interface

- Constants: `TRUSTED_HEIGHT, TARGET_HEIGHT, TRUSTING_PERIOD, CLOCK_DRIFT,
  REAL_CLOCK_DRIFT, IS_PRIMARY_CORRECT, FAULTY_RATIO, AllNodes`
- Variables: `localClock, state, nextHeight, nprobes, fetchedLightBlocks,
  lightBlockStatus, latestVerified, prevVerified, prevCurrent,
  prevLocalClock, prevVerdict, refClock, blockchain, Faulty`
- Required operators: `Init, Next, TypeOK, TargetHeightOnSuccessInv,
  CorrectnessInv, ProofOfChainOfTrustInv, NoFailedBlocksOnSuccessInv,
  SuccessOnCorrectPrimaryAndChainOfTrustLocal,
  SuccessOnCorrectPrimaryAndChainOfTrustGlobal, PrecisionInv`
- Required actions: `VerifyToTargetLoop, VerifyToTargetDone, AdvanceClocks`

Names and parameter order are exact. Auxiliary state is allowed.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine and
observable interface.

## Source record
Reconstructed from CometBFT's pinned executable light-client model and its
core-verification specification:

- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/Lightclient_003_draft.tla
- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/README.md
