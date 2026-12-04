# EQUINOX

EQUINOX is a benchmark for coding agents that write TLA+. Each task gives the
agent a natural-language description of a concurrent or distributed protocol.
The agent must write a TLA+ specification with the same behavior as the
protocol. The agent works offline.

The benchmark holds 201 tasks from 51 open-source projects. Each task comes
from a TLA+ or PlusCal specification that another project wrote. That
specification is the hidden scoring reference. The paper evaluates agents on
115 of these tasks.

## How scoring works

The evaluator does **not** use source similarity or a language-model judge.
It applies five mandatory checks, G1 to G5:

1. G1 checks that the package is safe and that SANY accepts it.
2. G2 checks that TLC runs the declared finite model to the end.
3. G3 checks that the model reaches more than one state.
4. G4 checks that the submission permits every reference behavior.
5. G5 checks that the submission permits no behavior that the reference
   forbids.

G4 and G5 together require bounded trace equivalence. A task passes only when
the submission passes all five checks. Read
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

## Dataset status

The flat `dataset/tasks/` directory holds 201 task packages. Each package
uses the same `hidden-eval-data/manifest.yaml` schema. Its `split` field
records whether the task is development, private, or unassigned. The dataset
contains 4 development tasks, 3 private tasks, and 194 unassigned tasks.

The curator derives four dataset-suitability properties. The generated
[`dataset/metadata.yaml`](dataset/metadata.yaml) records their states.
Property filters select a task set for one experiment.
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

Validate one task, then score the test submission against it:

```sh
uv run tlabench validate dataset/tasks/chang-roberts-election
uv run tlabench validate \
  dataset/tasks/chang-roberts-election \
  tests/fixtures/submissions/chang-roberts-election
uv run tlabench score \
  dataset/tasks/chang-roberts-election \
  tests/fixtures/submissions/chang-roberts-election
```

Plan one experiment without running an agent:

```sh
uv run tlabench run results/glm53-smoke \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --task-id abstract-thread-barrier --through plan
```

## Reproduce the paper

Read [`REPRODUCE.md`](REPRODUCE.md). It rebuilds every number, table, and
figure from the released records in `paper/records/`. It needs no agent
credentials and no network.
[`docs/EVALUATION.md`](docs/EVALUATION.md) records the fixed evaluator image
digest and the toolchain pins.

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
  and audit records.
- `src/data_analysis/`: the paper analysis. Turns the audited records into the
  macros, tables, and figures under `paper/`. No product code depends on it.
- `src/tla_toolkit/java/`: the SANY semantic exporter.
  `scripts/build-sany-shim` compiles it against the pinned JAR.
- `tests/`: the pytest suite. Keep tests focused and deterministic.
- `dataset/`: the complete dataset. It contains `metadata.yaml` and
  `tasks/<task>/`.
- `scripts/`: pinned TLA+ toolchain setup.
- `docs/`: the current policy documents. Covers architecture, dataset
  curation, and the benchmark evaluation system.
- `docker/`: the network-disabled evaluator image and sandbox
  configuration.
- `tests/fixtures/submissions/`: evaluator test data.
- `results/`: the raw evaluation records. A fresh clone has no `results/`.
  Every command that writes there creates it.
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

`LICENSE` and `pyproject.toml` record the license of the evaluation system
and the newly authored reference code: Apache-2.0. Imported files under
`dataset/tasks/<task>/upstream/` keep their original licenses. Each task
manifest records the license of its source.

## Limitations

`paper/sections/limitations.tex` states the limitations of the evaluation.
[`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) lists the open work.

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before you open a pull request.
