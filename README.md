# TLA-AgentBench

TLA-AgentBench tests offline coding agents. Each agent reads a
self-contained natural-language description of a concurrent or distributed
protocol. The agent must write a TLA+ or PlusCal specification that matches
the protocol's behavior.

The evaluator does **not** use source similarity or an LLM judge. Instead,
private checks do these things:

- Test that required states are reachable.
- Reject bad behaviors.
- Verify hidden safety and liveness properties.
- Test the specification under different parameters.

A task passes only when the submission passes all ten mandatory gates. See
[`docs/SCORING.md`](docs/SCORING.md) for the full gate list.

## Dataset strategy: artifact-first

The benchmark does not write new protocol transition systems. Each scored
oracle must come from an executable TLA+ or PlusCal specification that
another project wrote and maintains. Curators may add only these items:

- A mechanical namespace and observable wrapper.
- Finite TLC configurations.
- Hidden properties.
- Mechanical mutants.
- A prompt grounded in the source project's own text.

Curators must not invent transitions, invariants, or repairs.

Read [`docs/ARTIFACT-FIRST-DATASET.md`](docs/ARTIFACT-FIRST-DATASET.md) for
the full policy and the list of source projects. Read
[`docs/SOURCE-ADMISSION.md`](docs/SOURCE-ADMISSION.md) and
[`docs/TASK_SCHEMA.md`](docs/TASK_SCHEMA.md) to learn how a
source is admitted and packaged.

## Current status

The flat `dataset/tasks/` directory holds 207 committed packages. Each package uses
the same `task.yaml` schema; its `split` field records whether it is
development, private, or unassigned. The corpus currently contains 4
development tasks, 3 private tasks, and 200 unassigned tasks.

Each task declares five dataset-suitability properties. The generated
[`dataset/metadata.yaml`](dataset/metadata.yaml) verifies and
collects them. Repeated property filters select a task set for one experiment.
The system does not compute one general readiness state.

Read [`docs/TASK-PROPERTIES.md`](docs/TASK-PROPERTIES.md) for the property
definitions and update commands.

## Quick start

```sh
uv sync --extra dev
./scripts/fetch-tools
uv run tlabench validate-task dataset/tasks/chang-roberts-election
uv run tlabench lint-contract dataset/tasks/chang-roberts-election
uv run tlabench validate-submission \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
uv run tlabench score \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
uv run tlabench run-task-batch \
  --require source_provenance=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
uv run pytest
```

`scripts/fetch-tools` downloads TLA+ Tools 1.7.4 and checks its SHA-256
digest. Set `TLAPLUS_JAR` to point to another local copy of that pinned
artifact instead.
[`docs/EVALUATOR-IMAGE.md`](docs/EVALUATOR-IMAGE.md) records the current
frozen evaluator image digest, the toolchain pins, and the exact
reproduction command.

The repository has two Python packages and two CLIs:

- `tla_agent_bench` and `tlabench` run agents and evaluate submissions.
- `tla_dataset_curator` and `tlacurator` import sources and build the dataset.

The harness does not import the curator package. The curator can reuse
read-only parsing and validation code from the harness.

## Repository layout

- `src/tla_agent_bench/`: the Python package. Contains the CLI, schemas,
  validation code, runners, scoring, and statistics.
- `src/tla_dataset_curator/`: the dataset construction package. Contains
  source import, provenance checks, property derivation, and evidence audits.
  Its `sources/catalog.yaml` file lists the main upstream repositories.
- `tests/`: the pytest suite. Keep tests focused and deterministic.
- `dataset/`: the complete dataset. It contains `metadata.yaml` and
  `tasks/<task>/`.
- `scripts/`: four thin repository entry points for metadata, schemas, and
  the pinned TLA+ toolchain.
- `schemas/`: generated JSON schemas for every data contract.
- `docs/`: the current policy documents. Covers dataset strategy, source
  admission, task properties, scoring, and security.
- `docker/`: the network-disabled evaluator image and sandbox
  configuration.
- `examples/submissions/`: local evaluator fixtures.
- `results/`: generated evaluation evidence. Official runs populate this
  directory. It does not exist yet.

## Trust boundary

You can run the independent Python evaluator locally. You must run
untrusted submissions inside the provided container sandbox with
networking disabled. Generation runs inside a filesystem sandbox that
denies all reads and writes to the repository. Scoring runs inside a
`--network none` container with a read-only root filesystem, dropped
capabilities, and explicit CPU, memory, and PID limits.

Never mount private checks into an agent-generation container. Public
results must redact TLC traces, evaluator filenames, and hidden module
names.

Read [`docs/SECURITY.md`](docs/SECURITY.md) for the full trust model. Read
[`docs/CURATOR_GUIDE.md`](docs/CURATOR_GUIDE.md) for the source admission
rubric and the independent-construction workflow.

## License

The harness and newly authored oracle code use the Apache-2.0 license.
Newly authored prompts and dataset documentation use the CC BY 4.0 license.
Imported artifacts keep their original licenses.
