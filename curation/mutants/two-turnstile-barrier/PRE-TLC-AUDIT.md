# Two-turnstile barrier refreeze audit

Date: 2026-07-20

The exact contract has now been exercised with SANY, TLC, the pinned PlusCal
translator, the evaluator API, and the pinned networkless Docker image.

## Frozen package

The normalized task digest after refreshing the mutant evidence is:

`sha256:35f7522425111dbcfbd495e7a406d465713bf4200565d99681762eceb44bb8e8`.

The exact contract declares four closed aliases for the ten control phases,
the optional lock owner, participant-count bounds, and generation counters.
All seven observable variables use executable TLA+ type expressions. The
contract exposes ten parameterized actions and 19 evaluator checks.

`candidate-safety.cfg` and `candidate-liveness.cfg` independently execute the
required candidate-authored property operators. The existing fair-progress
check continues to evaluate hidden progress under candidate `Spec`.

Structural results:

- `tlabench lint-contract`: four aliases and seven variables checked, zero issues;
- `tlabench validate-task --private`: valid;
- whitespace/error check: clean.

## Refreshed executable evidence

All 12 retained mutants were rescored at the common pre-normalization task
digest
`sha256:3133adf4bb62f87415d67ce5871eb4caa46ddf84aa1721abfc72c42ee66226f5`
and all 12 were killed. Recording their new result hashes produced the frozen
digest above. The audit file digest is
`sha256:e4f84d4547f7a9a15a04a32a0f0a236f4e3352be5c2d8f8766cec044e7581c7a`.

At the frozen digest, direct TLA+ and genuine translated PlusCal both pass all
ten gate families in the pinned networkless image. Each mode admits all 20
positive traces, rejects all 20 negative traces, passes all required-action
and phase coverage, passes both refinement directions, and passes two safety,
five liveness/fairness, and two robustness checks. Both produce 43 small, 143
medium, and 21 edge distinct states and 1,078 aggregate distinct states.

- Direct result digest:
  `sha256:ededbf74e99b3de1e65551502b838906c344d74c3140cb038605dd5e8dbf4b6d`.
- PlusCal result digest:
  `sha256:bede94922d1741069d29c46078887d2e195d8fa09b01b6a66b4ccc7bdc8bec22`.

The old seed-1 frontier baseline predates prompt version 1.1 and remains
historical. It must not be reported as calibration for this frozen task.

## Remaining release blocker

Controlled candidate-property submissions remain to be added and scored.
`Safety == FALSE` must fail only the candidate safety gate, and
`Liveness == FALSE` must fail only the candidate liveness gate. Until those
counterfactuals pass, this task remains static-ready plus executable evidence;
it is not counted as fully refrozen in the global readiness totals.

## Provenance

The why-selected rationale and reference link remain unchanged. The task cites
the pinned MIT-licensed reusable-barrier artifacts in the official TLA+
Examples corpus.
