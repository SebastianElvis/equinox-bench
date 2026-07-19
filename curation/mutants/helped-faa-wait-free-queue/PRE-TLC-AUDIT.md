# Helped FAA queue exact-contract milestone

Date: 2026-07-20

This is a prompt-only, non-Java milestone. No SANY, TLC, PlusCal translator,
evaluator-API audit, or Docker command was run.

## Current package

The current unverified task digest is:

`sha256:faf7b036dad7be561812d9e71bbbac9fd57fcc57499ec3b948026de26b59a962`.

The exact contract declares ten closed aliases for the five phase strings,
three operation strings, six request-stage strings, distinguished-value
unions, ticket and cell ranges, and optional helper identities. All 17
observable variables use executable TLA+ type expressions. The completion
history has exact type `Seq(Thread)`; duplicate-freedom remains a Safety
obligation.

The contract exposes 15 parameterized actions and 28 evaluator checks.
`candidate-safety.cfg` and `candidate-liveness.cfg` independently execute the
required candidate-authored property operators. The existing candidate-Spec
progress and exact-fairness checks remain separate.

Pure structural results:

- `tlabench lint-contract`: 10 aliases and 17 variables checked, zero issues;
- `tlabench validate-task --private`: valid;
- whitespace/error check: clean.

## Historical evidence boundary

The existing evidence predates prompt version 1.1:

- 23 positive and 22 negative traces, 45 validated in total;
- 13 retained mutants, historically 13/13 killed;
- five fairness/lasso cases;
- historical evaluated-mutant digest
  `sha256:1ae0482a844c64169a4299363e44661f52e601d6485b1a5f9021f0135ec3811b`;
- historical normalized task digest
  `sha256:cde3af2ce1728acce34d2a323979bc8b41feb6e3a86fc722308a13413d847c49`.

Those results demonstrate that an earlier package had useful discriminators,
but they are not evidence for `faf7...`. In particular, the two newly added
candidate-property checks have never been executed. The repository also has a
direct TLA+ golden submission but no genuine PlusCal equivalent and no
controlled `Safety == FALSE` or `Liveness == FALSE` submissions for this
task.

## Serialized post-release plan

After the active calibration releases Java/TLC:

1. Reconfirm `faf7...`, run private validation and the evaluator-API isolation
   audit, and preserve digest-bound results.
2. Audit all 45 traces serially against the direct golden submission.
3. Score the 13 retained mutants at one common pre-normalization digest with
   one scorer and one TLC worker. Require 13/13 kills.
4. Record the mutant audit exactly once, producing a new final normalized
   digest. Do not predict or relabel that digest.
5. At the final digest, rerun private validation and evaluator-API isolation,
   then score the direct golden submission through all ten gates.
6. Author and translate a genuine PlusCal implementation and require the same
   observable behavior and all-gates verdict.
7. Add controlled candidate-property submissions; require `Safety == FALSE`
   to fail only safety and `Liveness == FALSE` to fail only liveness.
8. Update the fact sheet and canonical evidence with exact artifact hashes.
   Keep the current audit and trace files as explicitly historical evidence.
9. Run fresh early calibration only after the final task digest is frozen.
   Do not edit task-owned files afterward.

## Provenance

The why-selected rationale and all reference links remain unchanged. The task
continues to cite the PPoPP 2016 paper, author-hosted manuscript, pinned
authors' implementation, and MIT artifact license.
