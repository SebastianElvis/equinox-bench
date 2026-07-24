# Architecture overview

TLA-AgentBench has two one-way workflows.

## Dataset construction

1. Import a pinned upstream TLA+ or PlusCal source.
2. Create the prompt and evaluator artifacts.
3. Record five dataset-suitability properties in `tasks/<task>/task.yaml`.
4. Generate `registry/task-properties.yaml` from the task manifests and their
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
uv run python scripts/build_task_property_registry.py
```

## Evaluation

The batch runner reads the property registry. It records its hash and the
exact filter in the batch plan. It gives the agent only the public task
content. It gives the evaluator the private task content after generation.

```sh
uv run tlabench run-task-batch \
  --registry registry/task-properties.yaml \
  --require source_provenance=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
```

Agent results do not change task properties or filters. A dataset defect can
cause a new task revision, but a score cannot silently remove, replace, or
reweight a task.

## Storage

- `tasks/` contains task packages, imported upstream artifacts, and
  task-specific evidence.
- `registry/` contains only the generated task-property index.
- `results/` contains agent runs and evaluator results.

The evaluator does not write to `tasks/` or `registry/`.
