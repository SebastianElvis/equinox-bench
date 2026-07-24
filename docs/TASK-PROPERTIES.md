# Task properties

## Purpose

Every task declares compact dataset-suitability properties in `task.yaml`.
The generated `dataset/metadata.yaml` collects these properties for
filtering.

The metadata does not classify a task as ready or not ready. Different
experiments can require different property values.

## Property states

Each property has one of these states:

- `satisfied`: current hash-linked analysis supports the property;
- `not_satisfied`: current analysis shows that the property does not hold; or
- `unknown`: the required analysis is absent or incomplete.

Missing analysis is always `unknown`. It is never an implicit pass.

## Properties

| Property | Meaning | Analysis location |
|---|---|---|
| `source_provenance` | The pinned source, license, and imported file hashes are present. | `task.yaml` (`source`, `local_files`) |
| `bounded_execution` | The pinned source has a recorded bounded execution result. | `analysis/bounded-execution.yaml` |
| `task_definition` | The prompt and observable interface are present. | `prompt.md`, `interface.yaml` |
| `semantic_validation` | The semantic contract passed exact bidirectional source identity. | `analysis/semantic-validation/contract.yaml`, `analysis/semantic-validation/config.cfg`, `analysis/semantic-validation/identity.yaml` |
| `evaluator_validation` | The evaluator package and its machine-audited evidence are complete. | `evaluator/checks.yaml` and the rest of `evaluator/` |

Detailed counts and findings stay in the referenced analysis. They do not
become more top-level properties.

Every `RATIONALE.md` contains a generated human-readable evidence table and a
generated list of open gaps. These sections summarize the current machine
evidence. They do not replace it. Synchronize them with:

```sh
uv run tlacurator sync-rationales
```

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
uv run tlacurator sync-properties
```

Then regenerate the dataset metadata:

```sh
uv run tlacurator build-metadata
```

Use `--check` with each command in CI. Also run:

```sh
uv run tlacurator sync-rationales --check
```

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
all tasks. The batch plan records the metadata hash and the exact filter.
