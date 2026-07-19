# `scored-004` digest reconciliation and refreeze record

Date: 2026-07-20

This record is intentionally outside `tasks/private/scored-004` so that
updating curation evidence does not mutate the task package it describes.

## Reconciliation

The clean committed task directory before audit normalization hashed to:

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

This auxiliary digest is not an official task digest.

## Superseded historical evidence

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

Those old results remain useful historical evidence, but none is authoritative
for the refrozen package.

## Completed refreeze

The honest local serial refreeze completed with one TLC worker:

1. Private validation, 20 evaluator-API configurations, and all 40 traces
   passed at pre-normalization digest `622e...`.
2. All 14 retained mutants were scored serially at `622e...` and killed.
3. `record-mutant-audit` ran once, changing only
   `private/mutants.yaml` and producing final digest
   `sha256:ca20e999b9480ae61016a02c4985e80523dedf8315acdf169ab76efc5723ae0d`.
4. Private validation and all 20 evaluator-API configurations passed again at
   the final digest.
5. Direct TLA+ and genuine translated PlusCal each passed all ten gates at the
   final digest and each explored 747,390 TLC distinct states.
6. Fresh `Safety == FALSE` and `Liveness == FALSE` submissions failed only
   safety and liveness respectively at the final digest.
7. Canonical evidence and the fact sheet now bind the pre-normalization and
   final digests explicitly.

The direct and genuine PlusCal packages also pass all ten gates in the pinned,
network-disabled evaluator image at the same final task and submission
digests. The Docker evidence hashes are:

- direct: `sha256:2e7cb91009a740b1f167a9228b1fe233d37032668fad6affec046e3c5d4e5dd3`;
- PlusCal: `sha256:a12d241c2a2a46a39c8b4130c0023dfd3a925a18cb157148dab25eedbe2af3ae`.

Fresh frontier calibration remains. Do not edit task-owned files before
calibration; any later edit invalidates this refreeze.
