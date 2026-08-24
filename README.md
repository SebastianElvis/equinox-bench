# TLA-AgentBench

TLA-AgentBench tests offline coding agents. Each agent reads a
self-contained natural-language description of a concurrent or distributed
protocol. The agent must write a TLA+ specification that matches
the protocol's behavior.

The evaluator does **not** use source similarity or a language-model judge.
Instead, a private evaluator applies five mandatory checks. It builds the
package, executes the declared finite model, and rejects a one-state model.
It then checks both directions of bounded trace inclusion. The two directions
together require bounded trace equivalence. A task passes only when the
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

Install the toolchain. `scripts/build-sany-shim` needs a JDK, because it
compiles the SANY exporter against the pinned JAR.

```sh
uv sync --extra dev
./scripts/fetch-tools
./scripts/build-sany-shim
uv run pytest
```

`scripts/fetch-tools` downloads TLA+ Tools 1.7.4 and checks its SHA-256
digest. Set `TLAPLUS_JAR` to point to another local copy of that pinned JAR
file.

Validate one task, then score the example submission against it:

```sh
uv run tlabench validate dataset/tasks/chang-roberts-election
uv run tlabench validate \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
uv run tlabench score \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
```

Plan one experiment without running an agent:

```sh
uv run tlabench run results/glm53-smoke \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --task-id abstract-thread-barrier --through plan
```

To reproduce the paper from the released records, read
[`REPRODUCE.md`](REPRODUCE.md). It needs no agent credentials.
[`docs/EVALUATION.md`](docs/EVALUATION.md) records the current
fixed evaluator image digest, the toolchain pins, and the exact
reproduction command.

## Commands

The repository has four Python packages and three commands. Each command owns
one stage of the paper.

| Command | Package | Owns |
|---------|---------|------|
| `tlacurator` | `tla_dataset_curator` | Import a source and build a task. |
| `tlabench` | `tla_agent_bench` | Run an experiment and score its output. |
| `tlaanalysis` | `data_analysis` | Turn the records into the paper artifacts. |
| — | `tla_toolkit` | Parse TLA+ and run the pinned TLA+ Tools. |

`tlabench` has seven commands, in the order the paper runs them:

| Command | Step |
|---------|------|
| `validate` | Check a task package, and a submission against it. |
| `score` | Apply the five checks G1 to G5 to one submission. |
| `run` | Run one experiment as four stages: plan, generate, score, report. |
| `resume` | Settle every planned run that no record settles yet. |
| `summarize` | Report the measures of a finished experiment. |
| `export` | Write the result roots as one privacy-safe record. |
| `release` | Build and audit the public evidence that the paper reads. |

The build probe belongs to `tlacurator`, not to `tlabench`. It reports whether
a task builds and executes, which is a curation question. It derives no
benchmark score. Use `tlacurator run-batch`, `tlacurator evaluate`,
`tlacurator diagnose-candidate`, and `tlacurator check-behavior`.

The evaluation system does not import the curator package. The curator can reuse
read-only parsing and validation code from the evaluation system.
See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the system diagram and
the trust-boundary overview.

## Repository layout

- `src/tla_toolkit/`: the shared TLA+ reader. Parses TLA+ through SANY and
  runs the pinned TLA+ Tools. It holds no benchmark policy, so both other
  packages import it.
- `src/tla_agent_bench/`: the benchmark package. Contains the `tlabench` CLI,
  the run stages, and the statistics. Its `executor/` subpackage invokes one
  agent CLI, stages its workspace, and supervises its budgets. Its `tla/`
  subpackage builds and probes behavior graphs. Its `evaluator/` subpackage
  scores a fixed candidate against private data and exports one narrow
  interface to the rest of the evaluation system.
- `src/tla_dataset_curator/`: the dataset construction package. Contains
  source import, source record checks, property derivation, the build probe,
  and audit records. Its `sources/catalog.yaml` file lists the main source
  repositories.
- `src/data_analysis/`: the paper analysis. Turns the audited records into the
  macros, tables, and figures under `paper/`. No product code depends on it.
- `java/`: the SANY semantic exporter. `scripts/build-sany-shim` compiles it
  against the pinned JAR.
- `tests/`: the pytest suite. Keep tests focused and deterministic.
- `dataset/`: the complete dataset. It contains `metadata.yaml` and
  `tasks/<task>/`.
- `scripts/`: pinned TLA+ toolchain setup.
- `docs/`: the current policy documents. Covers architecture, dataset
  curation, and the benchmark evaluation system.
- `docker/`: the network-disabled evaluator image and sandbox
  configuration.
- `examples/submissions/`: local evaluator fixtures.
- `results/`: the raw evaluation records. This path is a symlink to a private
  repository that holds the campaign evidence with Git LFS. A fresh clone has
  no `results/`, and every command that writes there creates it. The public
  evidence lives in `paper/records/`, which every reader can read.
- `paper/records/`: the released public evidence. `tlabench release` writes
  it, and `tlaanalysis` reads it.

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

`pyproject.toml` records the license of the evaluation system and the newly
authored reference code: Apache-2.0. Imported files under
`dataset/tasks/<task>/upstream/` keep their original licenses. Each task
manifest records the license of its source.

## Limitations

`paper/sections/limitations.tex` states the limitations of the evaluation.
Contributors also keep `docs/LIMITATIONS.md`, an open-work list that the
submission archive does not carry.
