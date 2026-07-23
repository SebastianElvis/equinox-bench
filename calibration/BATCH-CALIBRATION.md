# Resumable breadth calibration

`tlabench run-breadth-batch` is the thin scheduling layer around the supervised
`run-breadth-agent` path. It exists to calibrate the exact 150-task scored slate
incrementally without treating build diagnostics as benchmark scores.

## Selection boundary

By default, the scheduler reads `registry/scored-slate.yaml` from `git HEAD`,
not from uncommitted working-tree bytes. It retains a scored task only when all
three of these paths are also committed:

- `breadth-task.yaml`;
- `semantic-contract.yaml`;
- `semantic-small.cfg`.

At the time this command was added, the exact slate contains 150 tasks and 18
meet that committed contract-mapped boundary. This is intentional. A curator
can add mappings incrementally, validate them, and commit each milestone. The
same default command then expands automatically from 18 toward 150; no manual
batch list or second registry is required. `--limit` limits tasks after
selection, and repeatable `--task-id` selects explicit mapped tasks while
preserving scored-slate order.

Always inspect the plan before allocating model capacity:

```sh
uv run tlabench run-breadth-batch \
  --agent codex \
  --model gpt-5.6-sol \
  --seeds 1 \
  --dry-run \
  --output results/plans/sol-seed1.json
```

The planning JSON includes the committed scored count, committed
contract-mapped count, selected tasks, exact run IDs, and which terminal slots
already exist. Planning does not invoke an agent, Docker, or a semantic
evaluator.

## Resumption and execution

Execution is sequential by default. A slot is the tuple `(task, agent, model,
seed)`. Its stable directory is derived from the existing supervised runner:

```text
results/breadth-agents/<task>-<agent>-seed<seed>-breadth/
```

A matching, parseable `run.json` with terminal fields is skipped. A mismatched
model, malformed record, or non-terminal record fails closed rather than being
silently reused. Therefore rerunning the same command resumes the schedule and
does not spend capacity on completed slots.

When provider capacity and credentials are available, first run a small pilot:

```sh
uv run tlabench run-breadth-batch \
  --agent codex \
  --model gpt-5.6-sol \
  --seeds 1 \
  --limit 3

uv run tlabench run-breadth-batch \
  --agent claude \
  --model claude-fable-5 \
  --seeds 1 \
  --limit 3
```

Then remove `--limit` to cover every currently committed contract-mapped task.
Use `--seeds 1,2,3` only after the one-seed pilot is operationally sound.
Repeat the dry run whenever new semantic mappings are committed.

Provider failures, infrastructure failures, unverified usage, and other
eligibility states remain in the original terminal `run.json`. The scheduler
does not retry them under a replacement identity, count them as incorrect, or
derive a pass rate. Batch plan and execution JSON deliberately keep
`official_pass` and `semantic_score` equal to `null`.

## Optional semantic sidecar

Add `--semantic` to invoke the task's bounded semantic checker after candidate
generation:

```sh
uv run tlabench run-breadth-batch \
  --agent codex \
  --model gpt-5.6-sol \
  --seeds 1 \
  --semantic \
  --semantic-image tla-agent-bench:semantic-current
```

The sidecar runs in a networkless Docker container and writes
`semantic-small.json` beside `run.json`. On resumption, an existing terminal
agent run is reused and a missing semantic result is generated if
`workspace/submission/Solution.tla` exists. An existing semantic result is not
overwritten.

The sidecar is a bounded calibration signal, not an official benchmark score.
Its raw result remains separate from the diagnostic agent record. Aggregate
pass rates should only be produced by a later scorer with an explicit
eligibility and semantic-evidence policy.

## Scaling loop

Use short feedback cycles instead of waiting for all 150 mappings:

1. Commit a validated group of task contracts and finite configurations.
2. Dry-run the scheduler and verify the increased mapped count.
3. Run one seed for both frontier agents on the new group.
4. Inspect raw eligibility, diagnostic, and semantic outputs separately.
5. If valid semantic pass rates approach or exceed 40%, prioritize harder
   artifact-backed tasks or stronger finite distinctions before expanding
   repeated seeds.
6. Commit the next validated group and resume.

This makes early calibration evidence available while the dataset is still
growing, without weakening the provenance-first or semantic-evaluation
requirements.
