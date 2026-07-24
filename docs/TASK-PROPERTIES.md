# Task properties

## Purpose

Every task declares compact dataset-suitability properties in `task.yaml`.
The generated `registry/task-properties.yaml` collects these properties for
filtering.

The registry does not classify a task as ready or not ready. Different
experiments can require different property values.

## Property states

Each property has one of these states:

- `satisfied`: current hash-linked evidence supports the property;
- `not_satisfied`: current evidence shows that the property does not hold; or
- `unknown`: the required evidence is absent or incomplete.

Missing evidence is always `unknown`. It is never an implicit pass.

## Properties

| Property | Meaning |
|---|---|
| `source_provenance` | The pinned source, license, and imported file hashes are present. |
| `bounded_execution` | The pinned source has a recorded bounded execution result. |
| `task_definition` | The prompt and observable interface are present. |
| `semantic_validation` | The semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | The private evaluator and its machine-audited evidence are complete. |

Detailed counts and findings stay in the referenced evidence. They do not
become more top-level properties.

## Task manifest

Every `task.yaml` contains:

```yaml
dataset_properties:
  source_provenance: satisfied
  bounded_execution: satisfied
  task_definition: satisfied
  semantic_validation: unknown
  evaluator_validation: unknown
```

Do not edit these values without evidence. Synchronize them with:

```sh
uv run python scripts/sync_task_properties.py
```

Then regenerate the registry:

```sh
uv run python scripts/build_task_property_registry.py
```

Use `--check` with either command in CI.

## Task selection

Use one `--require` option for each required property:

```sh
uv run tlabench run-task-batch \
  --require source_provenance=satisfied \
  --require task_definition=satisfied \
  --require semantic_validation=satisfied \
  --agent codex \
  --dry-run
```

The options form a conjunctive filter. Omit all `--require` options to select
all tasks. The batch plan records the registry hash and the exact filter.
