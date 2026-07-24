# Natural-language formalization task

## Model

Model a supervisor that repeatedly verifies a target using a primary peer and,
when needed, invokes an attack detector using secondary peers.

## State

`state` is one of initialization, verification loop, detector entry,
no-evidence, evidence-found, exhausted-primary, exhausted-secondary,
failed-initialization, or terminated control states. `output` is initially
`"none"` and becomes `"data"` after a no-evidence result. `INITDATA` is the
supplied initialization datum.

## Communication

Peer calls are abstracted into nondeterministic outcomes; no explicit
messages are modeled.

## Transitions

`NextInit` either enters the loop or fails initialization.
`NextVerifyToTarget` replaces/retries a primary, enters attack detection, or
exhausts primaries. `NextAttackDetector` reports no evidence, evidence, or
exhausted secondaries. `NextOutput` emits data after no evidence and returns
to verification. `NextTerminated` stutters in every terminal failure/evidence
state. `Next` is their disjunction.

## Faults

Untrusted peers may trigger verification failure or evidence detection; their
behavior is abstracted by nondeterministic branches.

## Fairness

No fairness or separate temporal specification is imposed.

## Properties

`InvEnoughPeers` excludes both peer-exhaustion states.

## Observable Interface

Expose constant `INITDATA`; variables `state`, `output`; and `Init`,
`NextInit`, `NextVerifyToTarget`, `NextAttackDetector`,
`NextVerifyAndDetect`, `NextOutput`, `NextTerminated`, `Next`,
`InvEnoughPeers`.

## Deliverables

Write executable `Solution.tla` preserving all control outcomes.

## Source record
Grounded in CometBFT's pinned [light-client supervisor draft](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/supervisor/supervisor_001_draft.tla).
