# Evaluation record inventory

This directory stores the public pass@3 evidence for the paper. The tracked
files support independent analysis without access to a local result workspace.

`pass3-codex/` stores the earlier checkpoint for the two Codex configurations.
`glm53/` stores the separate OpenCode and GLM-5.3 campaign.
The files in this directory store the final four-configuration campaign. The
paper reads only the final records and macros.

The archived run rows retain the historical `official_pass` and
`budget_compliant` fields. Those derived fields applied a token rule that the
experiment did not use. The paper analysis ignores those fields when a public
check record is present. It defines success as a pass on all five public checks.
It uses all 115 planned task groups for each configuration. Evaluator errors do
not reduce this denominator.

`rq3-repeat-plan.json` freezes the separate RQ3 experiment. It selects eight
stable-gate failures and three mixed-gate failures from the frozen Sol results.
Each task passed the strict behavior-suitability control.
It plans ten new attempts for each task. It does not change the RQ1 or RQ2
campaign.

`rq3-repeat-runs.json` will store the safe public confirmation rows after
scoring. `rq3-repeat-results.json` will store the focused RQ3 measures. The
paper macros, figure, and text will read the result record. The private raw
repository will keep prompts, event text, logs, workspaces, and submitted
bytes.

Create and review the scored run plan before generation:

```sh
uv run tlabench run results/rq3-repeat \
  --agent codex --model gpt-5.6-sol --effort max \
  --task-set paper/records/rq3-repeat-plan.json \
  --seed 4 --seed 5 --seed 6 --seed 7 --seed 8 \
  --seed 9 --seed 10 --seed 11 --seed 12 --seed 13 \
  --k 10 --require-behavior-suitability \
  --evaluator-image tla-agent-bench:rq3-strict \
  --through plan
```

Run the frozen plan. The score stage runs one candidate at a time.

```sh
uv run tlabench run results/rq3-repeat \
  --agent codex --model gpt-5.6-sol --effort max \
  --seed 4 --seed 5 --seed 6 --seed 7 --seed 8 \
  --seed 9 --seed 10 --seed 11 --seed 12 --seed 13 \
  --k 10 --require-behavior-suitability \
  --evaluator-image tla-agent-bench:rq3-strict \
  --preserve-existing-plan --from generate
```

Export the safe run record. Then generate the RQ3 result record:

```sh
uv run tlabench export \
  paper/records/rq3-repeat-runs.json results/rq3-repeat
uv run tlaanalysis rq3-results \
  --plan paper/records/rq3-repeat-plan.json \
  --baseline paper/records/clean-evaluation-runs.json \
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
submission files, and digests. The private raw repository keeps submitted
bytes.
