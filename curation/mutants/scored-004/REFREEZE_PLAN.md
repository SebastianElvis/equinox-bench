# `scored-004` digest reconciliation and refreeze plan

Date: 2026-07-20

This record is intentionally outside `tasks/private/scored-004` so that
updating curation evidence does not mutate the task package it describes.

## Reconciliation

The clean committed task directory currently hashes to:

`sha256:622e7ce8deb3781592af7e5715d4dc4c36303ccdb56eb6d3eac59498f7960a46`.

The latest canonical evidence instead names the transient normalized digest:

`sha256:a2ac2895852a7a9d0fa2117845a404006854d25d5541e51b6e2bf6f25a486521`.

The 14 retained mutants were evaluated at the common pre-normalization digest:

`sha256:f4547897b1032d308eb6dda55601f351ce7052bd4fcf3ddf3d4673a285a46e08`.

The `a2ac...` package was an intermediate working-tree state during commit
`40f03ec` and was not committed as a Git tree. Exhaustive comparison of the
current and parent versions of all ten task-owned paths changed by that commit
does not reconstruct it. No retained unreachable Git task tree has that
directory digest. Therefore repository history cannot prove the exact
byte-level delta from `a2ac...` to `622e...`.

The drift is consistent with task-owned documentation being completed after
the machine evidence was collected: the current `private/SOURCE_AUDIT.md`
describes the final score files and the common `f454...` mutant run, and
`RATIONALE.md` contains the expanded why-selected and source-link text. These
documents must remain in the refrozen package. Their current file digests are:

- `RATIONALE.md`:
  `sha256:f30aaf9151a81c5331cd895aeafe85abb338a72dde063f55715ec1ed390ad57d`
- `private/SOURCE_AUDIT.md`:
  `sha256:773419e8856aa0f69199bfdddcc74085d4c98fff4ec7699e17c631ac7bc437d3`

For change detection only, the current package excluding those two
documentation files hashes to:

`sha256:a68c298890d777128af521588b51ebdba04dd652a0cac87bc1f7b1075a680050`.

This auxiliary digest is not an official task digest and is not evidence that
the current executable package was evaluated. An official refreeze is still
required.

## Evidence that is stale for the current package

- `audit.json`, all 14 files under `results-refreeze/`,
  `validation-summary.json`, `direct-final-score.json`,
  `direct-local-final-refreeze.json`, `pluscal-final-score.json`,
  `pluscal-local-refreeze.json`, `safety-false-refreeze.json`, and
  `liveness-false-refreeze.json` refer to `f454...` or `a2ac...`, not the
  current package.
- `oracle-score-docker.json` and `oracle-score-local-final.json` refer to
  `f696...`; `oracle-score-local-v2.json` refers to `659075...`; and
  `oracle-score-local.json` refers to `adf30c...`.
- `trace-audit.json` and `trace-audit-refreeze.json` report 20 positive and 20
  negative witnesses with no failures, but do not bind their results to any
  task digest.
- `curation/fact-sheets/scored-004.yaml` names `a2ac...`.
- `docs/PLAN.md` and `docs/calibration/scored-004-seed1.md` still name the
  older `f696...` calibration package. `docs/BASELINES.md` summarizes that
  same run without recording the package digest in its table.

The old results remain useful historical evidence, but none is authoritative
for `622e...`.

## Post-release execution plan

Run the following sequence only after the current TLC owner releases the Java
and TLC resources:

1. Record `622e...` as the pre-refreeze input and make no further task-owned
   edits.
2. Run private task validation, observable-API isolation, and the 40-witness
   trace audit. The replacement trace-audit artifact must include the input
   task digest; if the current command does not emit one, wrap it in a
   digest-bound evidence record.
3. Score all 14 retained mutants serially with curation mode and one TLC
   process at a time. Require every raw result to name the same input digest
   and require a 14/14 kill rate.
4. Run `tlabench record-mutant-audit` once. This updates
   `private/mutants.yaml`, so it necessarily creates a new normalized task
   digest. Call that digest `D_final`; it cannot be predicted honestly before
   the result hashes are recorded.
5. At `D_final`, rerun private validation and observable-API isolation, then
   score the direct TLA+ oracle and the independently translated PlusCal
   oracle. Both must pass all ten gates.
6. At the same `D_final`, score the controlled `Safety == FALSE` and
   `Liveness == FALSE` submissions. Each must fail only its corresponding
   mandatory gate.
7. Rewrite `audit.json`, `validation-summary.json`, the fact sheet, and the
   canonical score/counterfactual artifacts to bind them to `D_final`.
   Preserve the raw pre-normalization mutant results and identify their common
   evaluated digest explicitly.
8. Run the fresh seed-1 Fable 5 and GPT-5.6 Sol early calibration only after
   `D_final` is frozen. Record agent/model versions, seed, task and submission
   digests, limits, runtime-metered usage, termination reason, trajectory
   hashes, and an independent networkless rescore.
9. Update `docs/calibration/scored-004-seed1.md`, `docs/BASELINES.md`, and
   `docs/PLAN.md` from that new run. Do not edit task-owned files afterward;
   any later task edit invalidates the refreeze and calibration.

No result should be relabeled from `a2ac...` to `D_final` without rerunning
the operation that produced it.
