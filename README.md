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
[`docs/BREADTH_TASK_SCHEMA.md`](docs/BREADTH_TASK_SCHEMA.md) to learn how a
source is admitted and packaged.

## Current status

The `breadth-tasks/` directory holds 201 committed packages.
[`registry/scored-slate.yaml`](registry/scored-slate.yaml) splits these into
150 tasks in the current breadth slate, 4 reserve tasks, and 47 retired or
replaced tasks. The registry keeps the retired tasks only as audit records.

Each of the 150 slate tasks has its own lifecycle record in
[`registry/semantic-readiness.yaml`](registry/semantic-readiness.yaml). This
file is generated, not hand-written. It tracks the nine lifecycle axes
defined in [`docs/TASK-STATE.md`](docs/TASK-STATE.md): source readiness,
simple diagnostics, mechanical binding, exact source identity, calibration,
and more. The latest generated inventory shows this status:

- 110 tasks have runtime-verified source readiness. 86 of these tasks also
  have an exact mechanical binding and pass exact-source identity.
- 17 tasks fully pass simple diagnostics (package, SANY, TLC, API, and
  coverage checks). Most other tasks pass only part of these diagnostics,
  because required-action reachability evidence is still incomplete.
- No task has started semantic calibration. No task is eligible for an
  official score yet. Breadth-first packaging is ahead of calibration and
  frontier evaluation.

Run `uv run python scripts/task_state.py <task-id>` to see one task's state.
Run the same script with `--needs-replacement` or `--not-calibrated` to list
open work.

A small set of hand-authored task packages remain from the retired pilot
phase. You can find them under `tasks/dev/`, `tasks/private/`, and
`examples/submissions/`. These packages exercise the older, non-breadth CLI
path. They are not part of the current dataset, and the project is not
adding more of them.

## Quick start

```sh
uv sync --extra dev
./scripts/fetch-tools
uv run tlabench validate-breadth-task breadth-tasks/<task>/breadth-task.yaml
uv run tlabench smoke-breadth-task breadth-tasks/<task>
uv run pytest
```

`scripts/fetch-tools` downloads TLA+ Tools 1.7.4 and checks its SHA-256
digest. Set `TLAPLUS_JAR` to point to another local copy of that pinned
artifact instead.
[`docs/EVALUATOR-IMAGE.md`](docs/EVALUATOR-IMAGE.md) records the current
frozen evaluator image digest, the toolchain pins, and the exact
reproduction command.

The `tlabench` CLI lives in `src/tla_agent_bench/cli.py`. It covers the full
breadth pipeline: `import-breadth-task`, `validate-breadth-task`,
`smoke-breadth-task`, `diagnose-breadth-candidate`,
`evaluate-breadth-semantics`, `run-breadth-agent`, and `run-breadth-batch`.
It also provides registry and provenance validation, scoring, trace and
mutant auditing, and the older single-task commands (`validate-task`,
`validate-submission`, `lint-contract`, `score`, `run-agent`) that the
legacy fixtures use.

## Repository layout

- `src/tla_agent_bench/`: the Python package. Contains the CLI, schemas,
  validation code, runners, scoring, and statistics.
- `tests/`: the pytest suite. Keep tests focused and deterministic.
- `breadth-tasks/<task>/`: one imported upstream artifact plus its
  benchmark metadata, prompt, and semantic evidence.
- `registry/`: the source, slate, readiness, and calibration registries.
  These files are generated. Do not hand-edit them; run the documented
  builder scripts instead.
- `calibration/`: generated calibration gold-probe evidence.
- `scripts/`: deterministic generation, audit, promotion, and maintenance
  commands.
- `schemas/`: generated JSON schemas for every data contract.
- `docs/`: the current policy documents. Covers dataset strategy, source
  admission, the task-package schema, task-state lifecycle, curation,
  scoring, and security.
- `docker/`: the network-disabled evaluator image and sandbox
  configuration.
- `tasks/dev`, `tasks/private`, `examples/submissions`: legacy
  hand-authored fixtures. The project keeps these to exercise the
  pre-breadth CLI path.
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
