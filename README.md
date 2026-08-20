# TLA-AgentBench

TLA-AgentBench tests offline coding agents. Each agent reads a
self-contained natural-language description of a concurrent or distributed
protocol. The agent must write a TLA+ specification that matches
the protocol's behavior.

The evaluator does **not** use source similarity or a language-model judge.
Instead, a private evaluator applies five mandatory checks. It builds the
package, executes the declared finite model, and rejects a one-state model.
It then checks both directions of bounded trace inclusion. The two directions
together decide bounded trace equivalence. A task passes only when the
submission passes all five checks. See
[`docs/EVALUATION.md`](docs/EVALUATION.md) for the full check list.

## Dataset strategy: source import

The benchmark does not write new protocol transition systems. Each scoring
reference must come from an executable TLA+ or PlusCal specification that
another project wrote and maintains. Curators may add only these items:

- A mechanical namespace adapter and observable adapter module.
- Finite TLC configurations.
- Hidden properties.
- Mechanical mutants.
- A prompt based on the source project's own documentation.

Curators must not invent transitions, invariants, or repairs.

Read [`docs/DATASET.md`](docs/DATASET.md) for the full policy, the list of
source projects, and how the curator validates and packages a source.

## Current status

The flat `dataset/tasks/` directory holds 207 committed packages. Each package uses
the same `hidden-eval-data/manifest.yaml` schema; its `split` field records whether it is
development, private, or unassigned. The dataset currently contains 4
development tasks, 3 private tasks, and 200 unassigned tasks.

Each task declares three dataset-suitability properties. The generated
[`dataset/metadata.yaml`](dataset/metadata.yaml) verifies and
collects them. Repeated property filters select a task set for one experiment.
The system does not compute one general readiness state.

Read [`docs/DATASET.md`](docs/DATASET.md) for the property definitions and
update commands.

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
  --require source_record=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
uv run tlabench run-evaluation results/glm53-smoke \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --task-id abstract-thread-barrier --through plan
uv run pytest
```

`scripts/fetch-tools` downloads TLA+ Tools 1.7.4 and checks its SHA-256
digest. Set `TLAPLUS_JAR` to point to another local copy of that pinned JAR
file.
[`docs/EVALUATION.md`](docs/EVALUATION.md) records the current
fixed evaluator image digest, the toolchain pins, and the exact
reproduction command.

The repository has two Python packages and two CLIs:

- `tla_agent_bench` and `tlabench` run agents and evaluate submissions.
- `tla_dataset_curator` and `tlacurator` import sources and build the dataset.

The evaluation system does not import the curator package. The curator can reuse
read-only parsing and validation code from the evaluation system.
See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the system diagram and
the trust-boundary overview.

## Repository layout

- `src/tla_agent_bench/`: the Python package. Contains the CLI, runners, and
  statistics. Its `executor/` subpackage invokes one agent CLI, stages its
  workspace, and supervises its budgets. Its `tla/` subpackage parses TLA+ and
  runs the pinned TLA+ Tools. Its `evaluator/` subpackage scores a fixed
  candidate against private data and exports one narrow interface to the rest
  of the evaluation system.
- `src/tla_dataset_curator/`: the dataset construction package. Contains
  source import, source record checks, property derivation, and audit records.
  Its `sources/catalog.yaml` file lists the main source repositories.
- `tests/`: the pytest suite. Keep tests focused and deterministic.
- `dataset/`: the complete dataset. It contains `metadata.yaml` and
  `tasks/<task>/`.
- `scripts/`: pinned TLA+ toolchain setup.
- `docs/`: the current policy documents. Covers architecture, dataset
  curation, and the benchmark evaluation system.
- `docker/`: the network-disabled evaluator image and sandbox
  configuration.
- `examples/submissions/`: local evaluator fixtures.
- `results/`: generated local evaluation records. Campaign commands populate
  these ignored result roots. The public finalizer writes redacted records to
  `paper/records/`.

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

Read [`docs/EVALUATION.md`](docs/EVALUATION.md) for the full trust model. Read
[`docs/DATASET.md`](docs/DATASET.md) for the source validation
rubric and the independent-construction workflow.

## License

The evaluation system and newly authored reference code use the Apache-2.0
license.
Newly authored prompts and dataset documentation use the CC BY 4.0 license.
Imported files keep their original licenses.
