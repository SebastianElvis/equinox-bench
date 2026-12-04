# User guide

This guide shows how to install EQUINOX, score a submission, and run an
agent. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) for the design. Read
[`../REPRODUCE.md`](../REPRODUCE.md) to rebuild the paper results.

## Install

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

## Score a submission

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

## Run an experiment

Plan one experiment without running an agent:

```sh
uv run tlabench run results/glm53-smoke \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --task-id abstract-thread-barrier --through plan
```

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
See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the system diagram and
the trust-boundary overview.
