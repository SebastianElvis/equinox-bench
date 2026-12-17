# Architecture

EQUINOX has two processes. One process generates a dataset. The other
process evaluates an agent on that dataset.

![Dataset construction](assets/dataset-pipeline.svg)

![Evaluation](assets/evaluation-flow.svg)

Read the first panel from the external repository to the versioned dataset.
The analysis row contains the records that support the dataset properties.
Read the second panel as two flows. The dataset contains the task input and the
hidden evaluation data. In the upper flow, the agent executor runs the agent.
The agent reads the task input and writes the raw results. In the lower flow,
the evaluator reads the raw results and the hidden evaluation data. It writes
the pass rate and the token efficiency. The evaluation system creates one
independent run for each selected task and seed. The green area is visible to
the agent. The red area stays hidden until the agent exits.

## Contents

- [Terms](#terms)
- [1. Generate a dataset](#1-generate-a-dataset)
- [2. Evaluate an agent](#2-evaluate-an-agent)
- [System boundaries](#system-boundaries)
- [Location map](#location-map)
- [Figure design basis](#figure-design-basis)
- [Update the diagram](#update-the-diagram)

## Terms

Use these terms in code, data, and documents:

- A **source project** is an external project that owns the imported files.
- A **source module** is the imported TLA+ or PlusCal module.
- A **source record** contains the repository, revision, license, source paths,
  and external dependencies. The local file list records imported hashes.
- A **task interface** defines the public names and signatures that a candidate
  must provide.
- A **source adapter** maps the public candidate names to private source module
  names. It also defines the source-side comparison inputs.
- An **adapter module** changes the namespace or observable interface. It does
  not change the behavior of the source module.
- A **validated transition system** is a pinned source module that passed
  every source validation check and one bounded execution. Only a validated
  transition system can become a task.
- The **scoring reference** is the pinned source module that the task package
  imported byte for byte. The benchmark does not write a reference module.
- A **check** is one executable evaluator operation.
- A **record** is a hash-linked file or result that supports a property.
- A **saved candidate** is the agent submission after the agent exits.
- The **evaluator** is the authoritative scoring procedure. It uses TLC to
  compare the behavior of the candidate and the scoring reference in both
  directions.
- A **planned run** is one selected task, seed, agent, model, and reasoning
  effort.
- A **run log** is the ordered record of events from one agent run.

Use one term for one meaning. Do not use `evaluator` for the scoring reference,
a curator check, or an Apalache check. Do not use `evidence` or `provenance`
as schema terms.

Readers and writers use `checks`, `runs`, `event_log`, `multiple_state`,
`required_behavior`, and `extra_behavior`.

The directory name `upstream/` is a compatibility name. Do not use this word
as a general term.

## 1. Generate a dataset

The `tla_dataset_curator` package and the `tlacurator` command build the
dataset.

The raw data comes from external repositories found through source discovery.
Each task pins an exact commit, executable TLA+
or PlusCal root, dependency closure, configuration, source document, and
license. The importer copies these files byte-for-byte to
`dataset/tasks/<task_id>/upstream/` and records their SHA-256 hashes.

The curator builds four directories for each task package:

- `upstream/` contains the immutable imported source files.
- `analysis/` contains curator records and optional source-run model files. It
  does not contain task inputs or scoring inputs. A task-definition review in
  this directory records a confirmed public prompt defect.
- `task-input/` contains the prompt, the public interface, and optional files
  and configurations for the agent.
- `hidden-eval-data/` contains the manifest and private scoring inputs.

The two private scoring inputs are the source adapter in
`hidden-eval-data/source-adapter.yaml` and the finite configuration in
`hidden-eval-data/behavior.cfg`. The evaluator reads both files. A
package that omits one file is not eligible for behavior scoring. The
curator does not create a missing input for an unqualified task.

The curator imports the pinned source, runs one bounded execution, and writes
the prompt and the observable interface. A source-derived control also records
whether behavior comparison fits the declared budget. A hash-bound negative
review can record that a prompt is not self-contained. These records determine
four property states in `dataset/metadata.yaml`. The task manifest does not
repeat these derived states. The metadata builder writes one hash-linked
index. It does not compute one general readiness state.

Before the source-derived control enters the evaluator, the curator stages one
canonical task copy. It removes the control output record from this copy. It
sets the generated rationale blocks to the no-record state. The evaluator and
the curator digest this exact copy. A later rationale sync does not make the
control record stale.

```sh
uv run tlacurator validate-source inventory.yaml \
  --checkout /path/to/source-checkout --output dataset/tasks/<task_id>
uv run tlacurator sync
```

### The curation-time independence boundary

The dataset process has its own trust boundary. It is not the same boundary as
the agent/evaluator split in the evaluation system. It separates the source module TLA+ text
from the prompt work:

- The prompt author derives the prompt from source documentation. The author records
  a source-to-sentence mapping.
- The author does not copy the source module TLA+ text, the TLA+ comments, or the
  module identifiers into the prompt.

This boundary makes the prompt an independent statement of the protocol. A
prompt copied from the source module describes the answer, not the problem.
The evaluator then measures transcription, not specification.

The boundary also protects the contamination controls. Opaque observable
aliases and hidden module names have no value if the prompt author copies the
source names.

The source-to-sentence mapping records the boundary. Each prompt requirement
maps to one source sentence. The mapping shows that the prompt comes from
prose. It does not show that the prompt alone determines the transition
system.

Benchmark results show prompt sufficiency after release. A prompt that only an
reader of the source documentation can satisfy makes every submission fail. Examine such a prompt
before you call the task hard.

Read `docs/DATASET.md` for the dataset rules. It records the curator workflow
and the required prompt sections.

## 2. Evaluate an agent

The `tla_agent_bench` package and the `tlabench` command run the benchmark.

The evaluation plan records the dataset metadata hash and property filters.
It also records the agent harness, language model, reasoning effort,
seeds, and agent budgets. The batch planner uses the property filters to
select task packages. It creates one planned run for each selected task and
seed under the fixed agent, model, and reasoning effort.

For each run, the runner creates a random workspace outside the repository. The
agent sees only the prompt, public files, quick reference, and requested TLA+
tools. A request service runs the tools in a separate network-disabled
container. The service handles one request at a time for each run. An agent can
start concurrent wrapper commands. Each tool container gets a 900-second
execution deadline after it starts. Each wrapper gets a 1080-second response
deadline after it creates its request. Thus, time in the service queue uses
part of the wrapper deadline. The request service uses the state of the named
container as the lifecycle record. It does not use the state of an attached
Docker client as that record. The public process evidence records the fixed
timeout event count. It does not record the command or tool output.

The runner can open more than one run at a time. Each run keeps its own
workspace, so concurrent runs stay independent. A thread pool bounds how many
run at once. The batch record follows plan order whatever the completion order
was, so a concurrent batch and a serial batch produce the same record.

An **agent executor** invokes an agent. The agent combines one language model,
one reasoning effort, and one agent harness. The harness builds the
command line and reads the event stream of the agent CLI. The agent executor
reports the token and tool counts. The supervision loop is the same for every
agent executor. It writes the run log, stops the agent at the first
exceeded budget, and returns an execution record. The execution record states
what the agent did. It makes no benchmark claim.

The `src/tla_agent_bench/executor/` package contains this component. Its
`__init__.py` states the whole public interface. The rest of the evaluation system uses
only those names. To support a new agent CLI, add one module in that package
and one registry entry. The run modes, the workspace, and the scorer do not
change.

The `src/tla_agent_bench/run/` package contains the run modes. Every mode uses
one workflow: stage a workspace outside the repository, run the agent, save the
candidate, and write one `run.json`. A mode adds only what it stages, which
prompt it builds, and which check it applies after the agent exits. Two modes
exist and they make different claims. The scored mode validates a released
task package and applies the evaluator, so its record can claim `official_pass`.
The diagnostic mode runs an intake task and applies the build probe only, so
its record pins `official_pass` to `None`. A mode can also defer its check to
the evaluation stage below.

The agent writes one candidate for that run. After the agent exits, the runner
saves the candidate and mounts the private part of the task package. The
scorer runs the five mandatory checks in a network-disabled container. Gates 1
to 3 form a chain, and gates 4 and 5 are the two behavior directions, which the
scorer applies to every submission that reaches them. It writes
digests, usage, eligibility, a redacted check summary, and the verdict to
`results/<run>/run.json`.

A check ends with one of four verdicts: `pass`, `fail`, `resource_limit`, or
`infrastructure_error`. A resource limit is a scored gate failure. An
infrastructure failure is not a protocol failure, so the two stay distinct. A
run that names an infrastructure error leaves the official denominator. A
`fail` or `resource_limit` verdict counts against the candidate. Read
`docs/EVALUATION.md` for the check list and the exact rule.

An evaluator can also run as a separate stage. `tlacurator evaluate` reads a
result directory instead of a dataset plan, applies the evaluators to the
saved candidates, writes one record for each evaluator under
`results/<run>/eval/`, and then reports what the directory says. Each record
names the digest of the candidate that it scored, so the stage skips work it
already did and refuses a record that scored a different candidate. One reader
joins these records into the run record, so an aggregator never learns which
stage produced a verdict.

The public release stores analysis evidence under `paper/records/`. It stores
the redacted run table, the exact agent submission files, the count-only
process rows, the derived agent-behavior insights, the retry ledger, the
aggregate results, and the control results. It does not store raw workspaces,
event logs, tool requests, or private evaluator records. The artifact audit
matches all run identities, submission digests, and retry records. It also
recomputes the agent-behavior insights before release. A process row marks an
incomplete event trace. The derived process contrasts exclude that row. The
official score and all non-process analyses retain the run.

The aggregator waits for three distinct eligible seeds for each task. It then
reports pass@3 and a task-clustered confidence interval. It also splits the
same tasks by domain, by difficulty, by safety or liveness, and by weak-memory
status. It reports pass@3 for each group. The scored run record states these
four facets, so the report needs no join against the dataset.

```sh
uv run tlacurator run-batch \
  --metadata dataset/metadata.yaml \
  --require source_record=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
```

Read `docs/EVALUATION.md` for the evaluator rules.

## System boundaries

- The benchmark evaluation system does not import the curator package.
- The evaluation system imports the private scoring code only through
  `tla_agent_bench.evaluator`.
- The `tla_agent_bench.tla` package does not import the evaluator. The
  agent-facing build probe uses that package during generation.
- The evaluator result schema lives in `tla_agent_bench.evaluator`. The
  public task schema in `tla_agent_bench.models` does not describe an
  evaluator verdict.
- One reader settles run eligibility for every aggregation in
  `tla_agent_bench.report`.
- One resolver in `tla_agent_bench.interface` settles the declared observable
  interface. The public task reader and the evaluator both call it, so the two
  sides cannot become inconsistent.
- The curator who writes a prompt does not copy the source module TLA+ text for that
  task.
- The agent cannot read the private part of the task package during
  generation.
- The scorer starts only after the agent process exits.
- An evaluation result never changes the dataset or its property filters.

## Location map

| Location | Purpose |
|---|---|
| `src/tla_toolkit/` | Parse TLA+ through SANY, and run the pinned TLA+ Tools. |
| `src/tla_dataset_curator/` | Generate and audit the dataset. |
| `src/tla_dataset_curator/build_probe.py` | Report whether a task builds, executes, and covers its actions. |
| `src/tla_agent_bench/` | Run agents and evaluate candidates. |
| `src/tla_agent_bench/run/` | Turn one task into one supervised agent run, and apply evaluators to saved candidates. |
| `src/tla_agent_bench/executor/` | Invoke one agent CLI, stage its workspace, and supervise its budgets. |
| `src/tla_agent_bench/report/` | Aggregate finished runs into reportable numbers. |
| `src/tla_agent_bench/tla/` | Build and probe behavior graphs for one task. |
| `src/tla_agent_bench/interface.py` | Resolve the declared observable interface of one task package. |
| `src/tla_agent_bench/evaluator/` | Score a saved candidate against the pinned source module, and contain the evaluator result schema. |
| `dataset/tasks/<task_id>/upstream/` | Store the immutable imported source. |
| `dataset/tasks/<task_id>/analysis/` | Store curator analysis records. |
| `dataset/tasks/<task_id>/task-input/` | Store the public files that define the agent task. |
| `dataset/tasks/<task_id>/hidden-eval-data/` | Store the private manifest and evaluator inputs. |
| `dataset/tasks/<task_id>/README.md` | Explain the task and its source record to curators. |
| `dataset/metadata.yaml` | Index task properties for selection. |
| `src/data_analysis/` | Turn the audited records into the paper artifacts. |
| `src/tla_toolkit/java/SanySemantics.java` | Export the SANY semantic graph of one module as JSON. |
| `src/tla_toolkit/java/SanyPositions.java` | Export the source position of each variable and definition as JSON. The evaluator image does not hold it. |
| `docker/` | Build the network-disabled evaluator image. |
| `tests/fixtures/submissions/` | Store evaluator test data. |
| `results/` | Store run and evaluation records. A fresh clone has no `results/`. |
| `paper/records/` | Store the public evaluation evidence, retry ledger, and exact agent submissions. |

## Figure design basis

The figure follows patterns from executable agent benchmarks. SWE-bench shows
the raw-source filter process. AppWorld separates task input, state, private
evaluation data, and reference validation. OSWorld and AndroidWorld show the
agent-environment loop and the post-run evaluator. Tau-bench marks the data
that the agent can and cannot see. CORE-Bench uses the candidate as the
handoff from execution to evaluation.

`paper/sections/related.tex` and `paper/refs.bib` hold the paper list and the
comparison.

## Update the diagram

Update the figure in the same PR as the change. This is necessary when a
change adds, removes, renames, or reroutes a block, an edge, or a boundary in
the figure. `CONTRIBUTING.md` gives the full test for an architecture-level
change.

Edit `docs/assets/dataset-pipeline.tex` or `docs/assets/evaluation-flow.tex`.
They are TikZ pictures and they are the only source of the two panels. The
same two files supply Figure 1 of the paper. Both input
`docs/assets/figure-style.tex`, which holds the shared colors and node styles,
so `pdflatex` must run inside `docs/assets`. Then run:

```sh
cd docs/assets
for panel in dataset-pipeline evaluation-flow; do
  pdflatex "$panel.tex"
  pdftocairo -svg "$panel.pdf" "$panel.svg"
  pdftocairo -png -r 150 -singlefile "$panel.pdf" "$panel"
  rm -f "$panel.aux" "$panel.log"
done
```

`make -C paper figures` runs the same build.

Correct the text that describes the figure. Commit the `.tex` file, the PDF,
the SVG, and the PNG together. `docs/DATASET.md` shows the first panel again,
and `docs/EVALUATION.md` shows the second panel again. These two files are the
only figure sources in the repository.
