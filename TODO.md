# TODO

This file records deferred work. Each item states the reason for the deferral
and the exact follow-up cost.

## Reconsider a PlusCal submission mode

We removed the PlusCal submission mode. It was premature: the evaluation system enforced
only one syntactic rule (`Solution.tla` must contain an `--algorithm` or
`--fair algorithm` block, then the pinned translator must run), while the
`docs/EVALUATION.md` policy promised a seven-part transparency test for
translator-generated action adapters that no code enforced. Human curator review
was the only check.

Add the mode again only with a complete treatment:

- a mechanical check for adapter transparency, not a prose review;
- direct-TLA+ and PlusCal parity records for every affected task;
- a decision about `PC`-prefixed label names in the observable interface.

Removed in this change: `SubmissionMode`, `SubmissionManifest.mode`, the
pre-translation validator, the `pcal.trans` scoring branch,
`TlaToolchain.translate_pluscal`, the `run-pluscal` request tool, the
`mode` result breakdown, the six `examples/submissions/*/pluscal/` fixtures, and
`docs/EVALUATION.md` section 2. Source PlusCal files are unaffected: the
curator still imports PlusCal roots, and
`tla_dataset_curator/evidence/generate_source_mutant_suite.py` still needs an
source `BEGIN TRANSLATION` region.

## Scrub PlusCal wording from task prompts

153 files under `dataset/tasks/*/prompt.md` still tell the agent to write "direct
TLA+ or PlusCal". The evaluation system now accepts direct TLA+ only, so this wording is
misleading. An untranslated PlusCal submission fails the package/build check.

We did not fix the wording in this change because `prompt.md` is inside the
package digest. Editing it changes `directory_digest(task_root)` for every
affected task, and seven `dataset/tasks/*/evaluator/audit.yaml` records plus the
notes under `dataset/tasks/*/evaluator/notes/` pin the old task digests. Those
records need a refreeze under the pinned network-disabled evaluator image, which
means new TLC runs.

Follow-up:

1. Remove the "or PlusCal" wording from the affected prompts.
2. Refreeze the affected task digests and audit records under the pinned
   evaluator image.
3. Update the pinned digests quoted in `docs/EVALUATION.md`.

## Make the execution check independent of host resources

The evaluation system no longer attests host CPU and memory, and no run is ineligible
because of host capacity. Check 2 (execution) and every per-check TLC timeout are
still wall-clock limits, so a slow host can fail a correct candidate.

Follow-up: express the execution check in a resource-independent unit, for
example completed TLC distinct states or explored depth, and keep wall clock only
as a behavior-comparison time limit.
