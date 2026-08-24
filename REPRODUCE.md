# Reproduce the results

This file maps each claim in the paper to the command that produces it.

There are two tiers. Tier 1 rebuilds every number, table, and figure from the
released records. It takes minutes, needs no agent credentials, and needs no
network. Tier 2 runs the agents again. It needs credentials for each agent
command line, and it costs money and days.

Start with tier 1. It reproduces every number the paper prints.

## What the archive holds

| Path | Holds |
|------|-------|
| `paper/records/` | The released public evidence. Every number comes from here. |
| `paper/` | The paper source, and the generated tables, figures, and macros. |
| `dataset/tasks/` | The 207 task packages, with the imported sources. |
| `src/` | The four Python packages. |
| `examples/submissions/` | Example agent output, for a local score run. |
| `docker/` | The network-disabled evaluator image. |

`results/` is absent. That path is a symlink to a private repository that
holds the raw campaign evidence with Git LFS: prompts, event text, logs,
workspaces, and submitted bytes. The released records in `paper/records/`
carry the verdicts, counts, and digests that the paper needs, with private
traces and hidden module names removed. Tier 1 does not read `results/`.

## Tier 1 — rebuild the paper from the released records

### Setup

Needs Python 3.12 or newer, `uv`, and a JDK. About 5 minutes.

```sh
uv sync --extra dev
./scripts/fetch-tools      # downloads TLA+ Tools 1.7.4 and checks its digest
./scripts/build-sany-shim  # compiles the SANY exporter; needs javac
uv run pytest
```

Three tests in `tests/test_task_properties.py` fail on a fresh clone. See
"Known failures" below.

### Claim to command

Run each command from the repository root. Each one writes under `paper/`.

| Paper item | Command | Output |
|------------|---------|--------|
| Every `\Macro` in the text | `uv run tlaanalysis macros` | `paper/records/results-macros.tex` |
| Table: source inventory, task families | `uv run tlaanalysis tables --task-set paper/records/eval-task-set.json` | `paper/tables/*.tex` |
| Figure: effectiveness and efficiency | `uv run --extra paper tlaanalysis figure-effectiveness --runs paper/records/clean-evaluation-runs.json --output paper/figures/effectiveness-efficiency.pdf` | `paper/figures/effectiveness-efficiency.pdf` |
| Figure: check survival, G1 to G5 | `uv run --extra paper tlaanalysis figure-check-survival --runs paper/records/clean-evaluation-runs.json --output paper/figures/check-survival.pdf` | `paper/figures/check-survival.pdf` |
| Figure: protocol families (RQ2) | `uv run --extra paper tlaanalysis figure-families --runs paper/records/clean-evaluation-runs.json --output paper/figures/protocol-families.pdf` | `paper/figures/protocol-families.pdf` |
| Figure: task overlap (RQ2) | `uv run --extra paper tlaanalysis figure-overlap --runs paper/records/clean-evaluation-runs.json --output paper/figures/task-overlap.pdf` | `paper/figures/task-overlap.pdf` |
| Figure: repeated attempts (RQ3) | `uv run --extra paper tlaanalysis figure-rq3 --results paper/records/rq3-repeat-results.json --output paper/figures/rq3-repeat-results.pdf` | `paper/figures/rq3-repeat-results.pdf` |

The `paper/Makefile` runs all of them:

```sh
make -C paper tables
make -C paper figures
make -C paper pdf      # needs a LaTeX installation with latexmk
```

Every artifact rebuilds byte for byte. After the three commands, `git status`
reports no change under `paper/`. A difference means a defect. Report it.

### Read the released evidence directly

```sh
uv run tlabench summarize paper/records/clean-evaluation-runs.json
uv run tlabench summarize paper/records/clean-evaluation-runs.json --kind task-mix
```

## Tier 2 — score and generate again

### Score one saved submission

This runs the real evaluator on example output. It applies the five checks
G1 to G5 against the hidden source module. It needs no agent credentials.
About 2 to 10 minutes for one task.

```sh
uv run tlabench validate \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct

uv run tlabench score \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
```

Score untrusted output only inside the container. `--docker` runs the
evaluator with networking disabled, a read-only root filesystem, dropped
capabilities, and explicit CPU, memory, and PID limits:

```sh
./scripts/build-evaluator-image
uv run tlabench score --docker \
  dataset/tasks/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct
```

Score one submission at a time. Every check timeout is a wall-clock value, so
a second scoring container at the same time reports a false infrastructure
error.

### Run the agents again

This is the expensive tier. It needs an installed and authenticated command
line for each agent, and it repeats the whole campaign. Read
[`docs/EVALUATION.md`](docs/EVALUATION.md) for the evaluator image digest, the
toolchain pins, and the host profile before you start.

```sh
# 1. Freeze the plan. This selects the tasks and the seeds. It runs no agent.
uv run tlabench run results/<name> \
  --agent codex --model gpt-5.6-sol --effort max \
  --seed 1 --seed 2 --seed 3 --k 3 \
  --require-behavior-suitability --through plan

# 2. Generate and score. Days, and it spends agent credit.
uv run tlabench run results/<name> \
  --agent codex --model gpt-5.6-sol --effort max \
  --seed 1 --seed 2 --seed 3 --k 3 \
  --preserve-existing-plan --from generate

# 3. Settle any run that a provider or a container dropped.
uv run tlabench resume results/<name>=codex,gpt-5.6-sol,max

# 4. Build and audit the public evidence.
uv run tlabench release results/<name> --records paper/records
```

`run` reads what is on disk at each stage, so `--from score` scores saved
output without generating it again. `resume` exits non-zero until the run
matrix matches the plan.

The RQ3 confirmation experiment uses a frozen task set. Its commands are in
[`paper/records/README.md`](paper/records/README.md).

## Known failures

Three tests fail on a fresh clone:

```
tests/test_task_properties.py::test_dataset_metadata_is_deterministic_builder_output
tests/test_task_properties.py::test_task_rationales_are_deterministic_builder_output
tests/test_task_properties.py::test_resource_limited_behavior_comparison_is_not_satisfied
```

A bounded behavior comparison record binds a digest of the evaluator code. Any
edit to that code marks the record stale, and the three tests then read the
dataset property state as `unknown` instead of a settled state.

This does not affect the results. The released records in `paper/records/` are
fixed files, and every number in the paper comes from them. Tier 1 reads those
files and does not read a dataset property state.

## Cost and time

| Step | Time | Needs |
|------|------|-------|
| Setup and tests | 5 to 15 minutes | Python 3.12, `uv`, JDK |
| Tier 1, every table and figure | 2 minutes | The setup above |
| Tier 1, the PDF | 3 minutes | A LaTeX installation |
| Tier 2, score one submission | 2 to 10 minutes | The setup above, and Docker for `--docker` |
| Tier 2, one full campaign | Days | Agent credentials, and agent credit |
