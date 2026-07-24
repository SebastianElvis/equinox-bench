# Natural-language formalization task

## Model

Model a CometBFT light-client fork detector comparing one primary and one
secondary peer between socially trusted height `TRUSTED_HEIGHT` and
`TARGET_HEIGHT`. Parameters bound the trusting period, assumed and real clock
drift, faulty-validator ratio, and whether each peer is correct.

## State

Keep a reference `blockchain`, its `refClock`, the client `localClock`, and the
monotonically faulty validator set. Record the detector phase and peer, the
primary's precomputed successful verification trace, a secondary trace, a
second primary trace used for cross-checking, the last common height, the next
height to try, and accumulated fork evidence.

Initially generate the reference chain through one height beyond the target,
choose a drift-bounded local clock, and start against the secondary. The
primary trace contains the trusted and target heights, consists only of
verified blocks, and must be a successful light-client execution. Both other
stores initially contain only the trusted block.

## Communication

A correct peer returns the reference light block at a requested height with
the matching commit. A faulty peer may return any light block permitted by
the modeled digital-signature constraints. Fetches do not time out.

## Transitions

- `CompareLast` fetches the secondary target. Matching target headers finish
  with no evidence. A mismatch starts evidence construction at the trusted
  height, or marks the peer faulty if there is no next primary-trace height.
- `CreateEvidence` obtains a verification trace from the suspect peer between
  the common and next heights. Failed verification marks that peer faulty.
  Successful verification with different headers records evidence and marks
  it found. Matching headers advance the common height and continue at the
  next reference-trace height, ending with no evidence when exhausted.
- After evidence against the secondary, `SwitchToPrimary` reverses the roles
  and cross-checks the primary against the secondary trace.
- Each system step also advances reference time monotonically and chooses a
  nonnegative local time within the actual drift envelope.

## Faults

Faulty peers may supply signature-admissible fork blocks. Faulty validators
are fixed by the generated chain model and never become correct under the
same identity. A too-large actual clock drift may invalidate guarantees that
depend on the configured drift.

## Fairness

No fairness is imposed by this bounded detector model.

## Properties

Evidence must imply that at least one peer is faulty. Two correct peers must
never produce evidence. Every recorded evidence item identifies a conflicting
header and a common-height block from which the suspect trace verified.
Accuracy excludes a missed active attack when the target remains trusted;
precision properties distinguish the local-clock gray zone.

## Observable Interface

- Constants: `AllNodes, TRUSTED_HEIGHT, TARGET_HEIGHT, TRUSTING_PERIOD,
  CLOCK_DRIFT, REAL_CLOCK_DRIFT, FAULTY_RATIO, IS_PRIMARY_CORRECT,
  IS_SECONDARY_CORRECT`
- Variables: `blockchain, localClock, refClock, Faulty, state,
  fetchedLightBlocks1, fetchedLightBlocks2, fetchedLightBlocks1b,
  commonHeight, nextHeightToTry, evidences`
- Required operators: `Init, Next, EvidenceWhenFaultyInv,
  NoEvidenceForCorrectInv, CommonHeightOnEvidenceInv, AccuracyInv`
- Required actions: `CompareLast,
  CreateEvidence(peer,isPeerCorrect,refBlocks,targetBlocks),
  SwitchToPrimary, CreateEvidenceForSecondary, CreateEvidenceForPrimary,
  AdvanceClocks`

Names and parameter order are exact. Auxiliary state is allowed.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine and
observable interface.

## Source record
Reconstructed from CometBFT's pinned fork-detector model, light-client
verification model, and detector design notes:

- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/detection/LCDetector_003_draft.tla
- https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/detection/README.md
