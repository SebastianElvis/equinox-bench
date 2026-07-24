# Natural-language formalization task

## Model

Specify the common verification interface used by CometBFT light-client
attack and detection models. Parameters define trusting period, assumed clock
drift, actual drift, and a faulty-validator ratio. A light block contains a
header with height, time, current and next validator sets, plus its commit
signers.

## State

The only module state is `localClock`, the light client's current time. The
operators consume trusted/untrusted blocks, stores, reference chains, peer
correctness, heights, and final verification state as arguments.

## Communication

Cryptographic signatures are abstracted as set membership. An untrusted
commit must be a subset of its header's validator set and contain strictly
more than two thirds of that set. A non-adjacent trust jump additionally
requires signatures from strictly more than one third of the trusted header's
next validator set.

## Transitions

This is a pure verification API, not a standalone transition system.
Untimed validation checks increasing height/time, commit quorum, and exact
validator-set continuity for adjacent headers. Timed validation additionally
requires the trusted header to be within its trusting period and optionally
rejects a future untrusted header. Return INVALID, failed trusting period,
success, or insufficient trust as appropriate.

## Faults

Adversarial headers and commits are allowed whenever they satisfy the
signature-set abstraction. Guarantees weaken when actual clock drift exceeds
the configured bound.

## Fairness

No temporal scheduling or fairness is defined by this API.

## Properties

`LightStoreInv` requires consecutive verified trust steps unless an
intermediate verified block exists or trust has expired. `CorrectnessInv`
requires every verified header to equal the reference blockchain.
`VerifyToTargetPost` combines trusted-origin, correct-peer, successful-target,
no-failed-block, and store-chain conditions.

## Observable Interface

- Constants: `TRUSTING_PERIOD, CLOCK_DRIFT, REAL_CLOCK_DRIFT, FAULTY_RATIO`
- Variables: `localClock`
- Required operators: `InTrustingPeriodLocal(header),
  InTrustingPeriodLocalSurely(header), IsLocalClockWithinDrift(local,global),
  SignedByOneThirdOfTrusted(trusted,untrusted),
  ValidAndVerifiedPreUntimed(trusted,untrusted),
  ValidAndVerifiedPre(trusted,untrusted,checkFuture),
  ValidAndVerifiedUntimed(trusted,untrusted),
  ValidAndVerified(trusted,untrusted,checkFuture),
  LightStoreInv(fetchedLightBlocks,lightBlockStatus),
  CorrectnessInv(blockchain,fetchedLightBlocks,lightBlockStatus),
  NoFailedBlocksOnSuccessInv(fetchedLightBlocks,lightBlockStatus),
  VerifyToTargetPost(blockchain,isPeerCorrect,fetchedLightBlocks,
  lightBlockStatus,trustedHeight,targetHeight,finalState)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module exposing this verification API.

## Source record
- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/attacks/LCVerificationApi_003_draft.tla
- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/README.md
