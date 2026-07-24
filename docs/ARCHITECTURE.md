# Architecture overview

TLA-AgentBench has two packages and two one-way workflows.

## Package boundary

`src/tla_agent_bench/` is the benchmark harness. It runs agents, supervises
their work, validates submissions, and evaluates results. It reads a finished
dataset. It never imports `tla_dataset_curator`.

`src/tla_dataset_curator/` constructs the dataset. It imports pinned sources,
checks provenance, derives suitability properties, and audits evaluator
evidence. It can reuse read-only TLA+ utilities from the harness.

The curator package has two data-oriented subpackages:

- `sources/` contains the declarative catalog of major upstream repositories.
- `evidence/` contains task-specific evidence builders and audit commands.

The root `scripts/` directory contains only thin repository entry points.
It does not contain source catalogs or task-specific curator logic.

## Dataset construction

1. Import a pinned upstream TLA+ or PlusCal source.
2. Create the prompt and evaluator artifacts.
3. Record five dataset-suitability properties in `dataset/tasks/<task>/task.yaml`.
4. Generate `dataset/metadata.yaml` from the task manifests and their
   evidence.
5. Define a task set with direct property filters.

The five properties are:

- `source_provenance`;
- `bounded_execution`;
- `task_definition`;
- `semantic_validation`; and
- `evaluator_validation`.

Each property is `satisfied`, `not_satisfied`, or `unknown`. There is no
general ready state. An experiment selects the properties that it needs.

Run these commands after a task or its evidence changes:

```sh
uv run python scripts/sync_task_properties.py
uv run python scripts/build_dataset_metadata.py
```

## Evaluation

The batch runner reads the dataset metadata. It records its hash and the
exact filter in the batch plan. It gives the agent only the public task
content. It gives the evaluator the private task content after generation.

```sh
uv run tlabench run-task-batch \
  --metadata dataset/metadata.yaml \
  --require source_provenance=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
```

Agent results do not change task properties or filters. A dataset defect can
cause a new task revision, but a score cannot silently remove, replace, or
reweight a task.

## Storage

- `dataset/metadata.yaml` contains the generated property index.
- `dataset/tasks/` contains task packages, imported upstream artifacts, and
  task-specific evidence.
- `results/` contains agent runs and evaluator results.

The evaluator does not write to `dataset/`.
