# Evaluation record inventory

This directory stores the public pass@3 evidence for the paper. The tracked
files support independent analysis without access to a local result workspace.

`pass3-codex/` keeps the task set of the earlier Codex checkpoint. `dataset/equinox-prompt-audit.yaml` reads it.
`glm53/` stores the separate OpenCode + GLM-5.3 campaign.
The files in this directory store the final four-agent campaign.
The paper combines its run record with the OpenCode + GLM-5.3 run record.

The earlier campaign reconciles two prompt experiments. It reuses runs for
47 tasks whose prompts did not change. It uses new runs for 68 tasks whose
prompts changed. Its plan binds both evaluator image digests to their source
commits. The evaluator review found no change to the scoring contract. The
private raw-results repository
keeps both complete prompt campaigns. Raw repository commit
`29ab6a41a5fadce6de9b6af27fb6a98badefa33f`
records the earlier four-agent campaign roots and confirmation root.
Raw repository commit
`1429ff8a3f8f356fd3eab417b0624b23a684dd8b`
records the earlier OpenCode + GLM-5.3 campaign root.

Checks of observable encodings, value shapes, transitions, and source identifiers revised the
prompts of 78 tasks. Every agent made new attempts on these tasks, and the
other attempts come from the campaign above. Two evaluator images scored every
attempt again with the scored profile, including its 8 TLC workers:
`tla-agent-bench:encoding-fix5@sha256:877d826f801301e0132cf531a53aef4361bd592fc1fddee609410e1f88b4401e`
(source `727ba2d8`) and the compatible
`tla-agent-bench:encoding-fix4@sha256:66bb4510cee8f14e5e330f174aa559b720481d3b358d9e4d7c9e1e7c1f7b1c07`
(source `d7a11de8`). The controls for every task with a later prompt revision
were calibrated again and merged into the control records. The raw repository
does not yet hold these local result roots.

An audit of the never-solved tasks (issue 78) found evaluator and task
defects. After the repair, the four-agent campaign was scored again. The
rescore reads each submission from `clean-agent-submissions.json` and applies
G1 to G5 in Docker, one submission at a time. Four evaluator images from
source commits `11afb27d`, `cec8e4e3`, `3a41dfa6`, and `7b923a55` score the
runs. The later images change only cases that the earlier image reported as an
infrastructure error. The plan binds each image to its source commit.

Some runs keep their earlier record:

- 32 runs omit a scored `.tla` or `.cfg` file from the public evidence, so they
  keep the earlier verdict. One more run, of `ewd840-apalache-instance`, was
  scored again from the raw repository.
- 5 runs of `saswap-succinct-atomic-swap` omit `Solution.tla`, and their task
  digest changed. They are recorded as failed validation with no checks.
- 7 runs failed validation before. The public evidence omits the file that
  caused the failure, so they keep that result.
- 1 run has no saved submission.

The rescore writes an empty file for each omitted auxiliary file that is not a
`.tla` or `.cfg` file. The scorer reads no such file. The run record keeps the
digest of the original submission.

The control records come from the same revision. `tlacurator
calibrate-references` and `tlacurator calibrate-controls` ran for the 115
tasks with 8 workers and 600 seconds for each direction.

The repair campaign replaces nine Claude Code generations and three OpenCode generations.
`clean-generation-retries.json` preserves the nine Claude Code attempts.
`glm53/generation-retries.json` preserves the three OpenCode attempts.
The final matrices include their eligible replacements.

The archived run rows retain the historical `official_pass` and
`budget_compliant` fields. Those derived fields applied a token rule that the
experiment did not use. The paper analysis ignores those fields when a public
check record is present. It defines success as a pass on all five public checks.
It uses all 115 planned task groups for each agent. Evaluator errors do
not reduce this denominator.

`rq3-repeat-plan.json` freezes the separate confirmation experiment.
It includes the 10 stable-check tasks and one mixed-check task that remain eligible in the Sol baseline.
Both behaviour checks accept the source-derived control of every selected task.
`rq3-repeat-reference-calibration.json` preserves the exact control input that the plan hashes.
The plan pins Codex 0.166.0, because the baseline uses several Codex versions.
It plans ten confirmation attempts per task.
The confirmation matrix reuses 100 generations with unchanged task inputs and generation settings.
The campaign generates 10 new confirmation attempts.

`rq3-repeat-baseline-runs.json` keeps the baseline that froze the confirmation cohort.
`rq3-repeat-runs.json` stores the safe public confirmation rows.
`rq3-repeat-results.json` stores the focused confirmation measures. The paper macros,
figure, and text read the result record. The private raw result roots keep
prompts, event text, logs, workspaces, and submitted bytes.

Create and review the scored run plan before generation:

```sh
uv run tlaanalysis confirmation-plan \
  --baseline paper/records/rq3-repeat-baseline-runs.json \
  --positive-controls paper/records/rq3-repeat-reference-calibration.json \
  --stable-tasks 10 --mixed-tasks 1 --cli-version "codex-cli 0.166.0" \
  --evaluator-image \
    tla-agent-bench:encoding-fix5@sha256:877d826f801301e0132cf531a53aef4361bd592fc1fddee609410e1f88b4401e \
  --evaluator-version 0.1.0 \
  --output paper/records/rq3-repeat-plan.json
uv run tlabench run results/equinox-rq3-rerun-sol \
  --agent codex --model gpt-5.6-sol --effort max \
  --task-set paper/records/rq3-repeat-plan.json \
  --seed 4 --seed 5 --seed 6 --seed 7 --seed 8 \
  --seed 9 --seed 10 --seed 11 --seed 12 --seed 13 \
  --k 10 --evaluator-image \
    tla-agent-bench:encoding-fix5@sha256:877d826f801301e0132cf531a53aef4361bd592fc1fddee609410e1f88b4401e \
  --through plan
```

Run the frozen plan. The score stage runs one candidate at a time.

```sh
uv run tlabench run results/equinox-rq3-rerun-sol \
  --agent codex --model gpt-5.6-sol --effort max \
  --seed 4 --seed 5 --seed 6 --seed 7 --seed 8 \
  --seed 9 --seed 10 --seed 11 --seed 12 --seed 13 \
  --k 10 --evaluator-image \
    tla-agent-bench:encoding-fix5@sha256:877d826f801301e0132cf531a53aef4361bd592fc1fddee609410e1f88b4401e \
  --preserve-existing-plan --from generate
```

Export the safe run record. Then generate the confirmation result record:

```sh
uv run tlabench export \
  paper/records/rq3-repeat-runs.json results/equinox-rq3-rerun-sol
uv run tlaanalysis confirmation-results \
  --plan paper/records/rq3-repeat-plan.json \
  --baseline paper/records/rq3-repeat-baseline-runs.json \
  --confirmation paper/records/rq3-repeat-runs.json \
  --output paper/records/rq3-repeat-results.json
```

Run these commands to regenerate the final macros, tables, and figures:

```sh
make -C paper tables
make -C paper figures
make -C paper pdf
```

Do not commit raw prompts, event text, standard error, tool output, local paths,
workspaces, or private evaluator records. These files can expose hidden
evaluation data. The public evidence keeps safe verdicts, counts, declared
submission files, and digests. The private raw result roots keep submitted
bytes.
