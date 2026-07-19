# Recoverable atomic commit exact-contract milestone

Date: 2026-07-20

This is a prompt-only, non-Java milestone. No SANY, TLC, PlusCal translator,
evaluator-API audit, or Docker command was run.

## Current package

The current unverified task digest is:

`sha256:5c40c59f726432bdeca49c573ac4c2e215bc5d25a514c62124bb38f6f76e8fe2`.

The exact contract declares ten closed aliases for coordinators and actors,
bounded epochs and crashes, coordinator phases, votes, participant states,
decisions, terminal decisions, and durable message records. All 12 observable
variables use executable TLA+ type expressions. The contract exposes ten
parameterized actions and 19 evaluator checks.

`candidate-safety.cfg` and `candidate-liveness.cfg` independently execute the
required candidate-authored property operators. The existing fair-termination
check still evaluates hidden progress under candidate `Spec`.

Pure structural results:

- `tlabench lint-contract`: ten aliases and 12 variables checked, zero issues;
- `tlabench validate-task --private`: valid;
- whitespace/error check: clean.

## Historical evidence boundary

The task-owned corpus contains 20 positive and 20 negative traces, all marked
machine validated, and 12 retained mutants, all marked machine distinguished.
The external audit reports 12/12 kills. That evidence predates prompt version
1.1:

- historical evaluated-mutant digest
  `sha256:bac5ea92d8e27b6684d8267098e4925559d8b804ffa4d166a27d60ca03aa5ddc`;
- historical normalized task digest
  `sha256:b84b4201e7e071d46544d98e01292366fce7888b1fb8f2ccdd66ba8a6dfe218c`;
- four fairness/lasso cases.

The external trace audit reports 40 validated traces but does not bind its
result to a task digest. None of that evidence is authoritative for
`5c40...`, and the two new candidate-property checks have never been
executed. The repository has a direct TLA+ oracle submission but no genuine
PlusCal equivalent and no controlled `Safety == FALSE` or
`Liveness == FALSE` submissions for this task.

The existing seed-1 frontier baseline also predates prompt version 1.1 and
must not be reported as calibration for the refrozen task.

## Serialized post-run plan

After the active calibration releases Java/TLC:

1. Reconfirm `5c40...`, run private validation and evaluator-API isolation,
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

The why-selected rationale and both reference links remain unchanged. The task
cites the pinned MIT-licensed official TLA+ transaction-commit artifacts and
the Gray–Lamport transaction-commit paper.
