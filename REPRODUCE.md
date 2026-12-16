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
| `records/` | The released public evidence. Every number comes from here. |
| `dataset/tasks/` | The 201 task packages, with the imported sources. |
| `src/` | The four Python packages. |
| `tests/fixtures/submissions/` | Saved output for a local score test. |
| `docker/` | The network-disabled evaluator image. |

The archive omits `results/`. Local campaigns use private result roots for
prompts, event text, logs, workspaces, and submitted bytes.
The released records in `records/`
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

### Claim to command

Run each command from the repository root. Each one writes under `records/` or `build/`.

| Paper item | Command | Output |
|------------|---------|--------|
| Every `\Macro` in the text | `uv run tlaanalysis macros` | `records/results-macros.tex` |
| Table: source inventory, task families | `uv run tlaanalysis tables --task-set records/eval-task-set.json` | `records/tables/*.tex` |
| Figure: pass@1 and pass@3 by agent | `uv run --extra paper tlaanalysis figure-effectiveness --runs records/clean-evaluation-runs.json --supplemental-runs records/glm53/evaluation-runs.json --output build/figures/agent-pass-rates.pdf` | `build/figures/agent-pass-rates.pdf` |
| Figure: how failed attempts end | `uv run --extra paper tlaanalysis figure-failure-endings --runs records/clean-evaluation-runs.json --supplemental-runs records/glm53/evaluation-runs.json --output build/figures/failure-endings.pdf` | `build/figures/failure-endings.pdf` |
| Figure: check survival, G1 to G5 | `uv run --extra paper tlaanalysis figure-check-survival --runs records/clean-evaluation-runs.json --supplemental-runs records/glm53/evaluation-runs.json --output build/figures/check-survival.pdf` | `build/figures/check-survival.pdf` |
| Figure: protocol families | `uv run --extra paper tlaanalysis figure-families --runs records/clean-evaluation-runs.json --supplemental-runs records/glm53/evaluation-runs.json --output build/figures/protocol-families.pdf` | `build/figures/protocol-families.pdf` |
| Figure: task overlap | `uv run --extra paper tlaanalysis figure-overlap --runs records/clean-evaluation-runs.json --supplemental-runs records/glm53/evaluation-runs.json --output build/figures/task-overlap.pdf` | `build/figures/task-overlap.pdf` |
| Figure: repeated attempts | `uv run --extra paper tlaanalysis figure-confirmation --results records/rq3-repeat-results.json --output build/figures/confirmation.pdf` | `build/figures/confirmation.pdf` |

Every committed artifact rebuilds byte for byte. After the commands,
`git status` reports no change under `records/`. A difference means a defect.
Report it.

### Read the released evidence directly

```sh
uv run tlabench summarize records/clean-evaluation-runs.json
uv run tlabench summarize records/clean-evaluation-runs.json --kind task-mix
```

## Tier 2 — score and generate again

### Score one saved submission

This runs the real evaluator on saved test output. It applies the five checks
G1 to G5 against the hidden source module. It needs no agent credentials.
About 2 to 10 minutes for one task.

```sh
uv run tlabench validate \
  dataset/tasks/chang-roberts-election \
  tests/fixtures/submissions/chang-roberts-election

uv run tlabench score \
  dataset/tasks/chang-roberts-election \
  tests/fixtures/submissions/chang-roberts-election
```

Score untrusted output only inside the container. `--docker` runs the
evaluator with networking disabled, a read-only root filesystem, dropped
capabilities, and explicit CPU, memory, and PID limits:

```sh
./scripts/build-evaluator-image
uv run tlabench score --docker \
  dataset/tasks/chang-roberts-election \
  tests/fixtures/submissions/chang-roberts-election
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
uv run tlabench release results/<name> --records records
```

`run` reads what is on disk at each stage, so `--from score` scores saved
output without generating it again. `resume` exits non-zero until the run
matrix matches the plan.

The supporting confirmation experiment uses a frozen task set. Its commands are in
[`records/README.md`](records/README.md).

## Known failures

The repository has no expected test failure after the required tools are
installed. A missing TLA+ JAR or SANY exporter causes an explicit setup error.

## Cost and time

| Step | Time | Needs |
|------|------|-------|
| Setup and tests | 5 to 15 minutes | Python 3.12, `uv`, JDK |
| Tier 1, every table and figure | 2 minutes | The setup above |
| Tier 1, the PDF | 3 minutes | A LaTeX installation |
| Tier 2, score one submission | 2 to 10 minutes | The setup above, and Docker for `--docker` |
| Tier 2, one full campaign | Days | Agent credentials, and agent credit |
