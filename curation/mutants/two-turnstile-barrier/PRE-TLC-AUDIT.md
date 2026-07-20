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

## Controlled candidate-property evidence

Persistent direct-TLA+ controls now preserve the oracle module byte for byte
except for the intended property definition. Both packages validate against
the public submission contract and were scored at the frozen task digest in
the pinned networkless image with eight TLC workers.

- `safety-false` defines `Safety == FALSE`. All nine other gate families pass;
  only `safety` fails. Its evaluator submission digest is
  `sha256:bf73e38800855e2deed54b3a78926ab61f9b4f1e03ca4255c1b6f540a23eefb0`,
  and `safety-false-score.json` has SHA-256
  `44bb230a1e3326cf5b5adcdcf0daf01892f0915ed3052122d2bba62a9f24fd9b`.
- `liveness-false` defines `Liveness == FALSE`. All nine other gate families
  pass; only `liveness` fails. Its evaluator submission digest is
  `sha256:54f982d18430625a0dac92777880b1b7440268ec3721735dedb941c280e0bd11`,
  and `liveness-false-score.json` has SHA-256
  `7b7e85cefa1426216595f733d5485c3b7c70e503b677974a064d2ac4c9255ca0`.

Each control explores 1,035 aggregate distinct states. These isolated
counterfactual verdicts close the final task-local refreeze blocker.

## Provenance

The why-selected rationale and reference link remain unchanged. The task cites
the pinned MIT-licensed reusable-barrier artifacts in the official TLA+
Examples corpus.
