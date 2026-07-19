# Two-turnstile barrier exact-contract milestone

Date: 2026-07-20

This is a prompt-only, non-Java milestone. No SANY, TLC, PlusCal translator,
evaluator-API audit, or Docker command was run.

## Current package

The current unverified task digest is:

`sha256:3133adf4bb62f87415d67ce5871eb4caa46ddf84aa1721abfc72c42ee66226f5`.

The exact contract declares four closed aliases for the ten control phases,
the optional lock owner, participant-count bounds, and generation counters.
All seven observable variables use executable TLA+ type expressions. The
contract exposes ten parameterized actions and 19 evaluator checks.

`candidate-safety.cfg` and `candidate-liveness.cfg` independently execute the
required candidate-authored property operators. The existing fair-progress
check continues to evaluate hidden progress under candidate `Spec`.

Pure structural results:

- `tlabench lint-contract`: four aliases and seven variables checked, zero issues;
- `tlabench validate-task --private`: valid;
- whitespace/error check: clean.

## Historical evidence boundary

The task-owned corpus contains 20 positive and 20 negative traces, all marked
machine validated, and 12 retained mutants, all marked machine distinguished.
The external audit reports 12/12 kills. That evidence predates prompt version
1.1:

- historical evaluated-mutant digest
  `sha256:b7e5fcf2a6def9d5219fde51bfdba101f03eee19c592928f60aa3d89bb3bf008`;
- historical normalized task digest
  `sha256:0ccbc6473ac9ed9ccc2161a14b6d43d3fbed6006fa17133fd46afccf84f1996e`;
- four fairness/lasso cases.

The external trace audit reports 40 validated traces but does not bind its
result to a task digest. None of that evidence is authoritative for
`3133...`, and the two new candidate-property checks have never been
executed. The repository has a direct TLA+ oracle submission but no genuine
PlusCal equivalent and no controlled `Safety == FALSE` or
`Liveness == FALSE` submissions for this task.

The existing seed-1 frontier baseline also predates prompt version 1.1 and
must not be reported as calibration for the refrozen task.

## Serialized post-run plan

After the active calibration releases Java/TLC:

1. Reconfirm `3133...`, run private validation and evaluator-API isolation,
   and preserve digest-bound results.
2. Audit all 40 traces serially against the direct oracle submission.
3. Score all 12 retained mutants at one common pre-normalization digest with
   one scorer and one TLC worker. Require 12/12 kills.
4. Record the mutant audit exactly once, producing a new final normalized
   digest. Do not predict or relabel that digest.
5. At the final digest, rerun private validation and evaluator-API isolation,
   then score the direct oracle through all ten gates.
6. Author and translate a genuine PlusCal implementation and require the same
   observable behavior and all-gates verdict.
7. Add controlled candidate-property submissions; require `Safety == FALSE`
   to fail only safety and `Liveness == FALSE` to fail only liveness.
8. Update the fact sheet and canonical evidence with exact artifact hashes.
   Keep current audit and trace files explicitly historical.
9. Rerun the complete early-calibration seed schedule only after the final
   task digest is frozen. Do not edit task-owned files afterward.

## Provenance

The why-selected rationale and reference link remain unchanged. The task cites
the pinned MIT-licensed reusable-barrier artifacts in the official TLA+
Examples corpus.
