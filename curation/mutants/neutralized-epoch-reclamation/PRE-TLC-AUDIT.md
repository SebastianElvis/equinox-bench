# Neutralized epoch reclamation exact-contract milestone

Date: 2026-07-20

This is a prompt-only, non-Java milestone. No SANY, TLC, PlusCal translator,
evaluator-API audit, or Docker command was run.

## Current package

The current unverified task digest is:

`sha256:241db8f3b41977050e69cafee5ce5096fc8818afe581f90f8a68acc201d7c915`.

The exact contract declares five closed aliases for the five lifecycle
strings, bounded monotone epochs, bounded monotone recovery incarnations, and
the distinguished `None` unions. All 13 observable variables use executable
TLA+ type expressions. The contract exposes 11 parameterized actions and 24
evaluator checks.

`candidate-safety.cfg` and `candidate-liveness.cfg` independently execute the
required candidate-authored property operators. The existing candidate-Spec
progress and exact-fairness checks remain separate.

Pure structural results:

- `tlabench lint-contract`: five aliases and 13 variables checked, zero issues;
- `tlabench validate-task --private`: valid;
- whitespace/error check: clean.

## Historical evidence boundary

The task-owned corpus contains 20 positive and 20 negative traces, all marked
machine validated, and 12 retained mutants, all marked machine distinguished.
The external audit reports 12/12 kills. That evidence predates prompt version
1.1:

- historical evaluated-mutant digest
  `sha256:6f2726f9b3af3e15813a98639f99f0cf5abfd31539f053db4e32cad98d131504`;
- historical normalized task digest
  `sha256:eec812518f8be2555832434824fd563af06446277e17067cce18659705446774`;
- four fairness/lasso cases.

Those results demonstrate that an earlier package had useful discriminators,
but they are not evidence for `241d...`. There is no digest-bound external
trace-audit artifact, and the two new candidate-property checks have never
been executed. The repository has a direct TLA+ submission but no genuine
PlusCal equivalent and no controlled `Safety == FALSE` or
`Liveness == FALSE` submissions for this task.

## Serialized post-run plan

After the active calibration releases Java/TLC:

1. Reconfirm `241d...`, run private validation and the evaluator-API isolation
   audit, and preserve digest-bound results.
2. Audit all 40 traces serially against the direct oracle submission.
3. Score all 12 retained mutants at one common pre-normalization digest with
   one scorer and one TLC worker. Require 12/12 kills.
4. Record the mutant audit exactly once, producing a new final normalized
   digest. Do not predict or relabel that digest.
5. At the final digest, rerun private validation and evaluator-API isolation,
   then score the direct submission through all ten gates.
6. Author and translate a genuine PlusCal implementation and require the same
   observable behavior and all-gates verdict.
7. Add controlled candidate-property submissions; require `Safety == FALSE`
   to fail only safety and `Liveness == FALSE` to fail only liveness.
8. Update the fact sheet and canonical evidence with exact artifact hashes.
   Keep the current audit/build files as explicitly historical evidence.
9. Run fresh early calibration only after the final task digest is frozen.
   Do not edit task-owned files afterward.

## Provenance

The why-selected rationale and reference list remain unchanged. The task cites
the arXiv paper, author-hosted paper, author implementation page, archived
repository index, and the local paper copy recorded in the fact sheet.
