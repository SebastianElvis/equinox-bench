Reading additional input from stdin...
2026-07-25T14:54:27.566130Z ERROR codex_models_manager::cache: failed to load models cache: missing field `supports_reasoning_summaries` at line 88 column 5
OpenAI Codex v0.144.6
--------
workdir: /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
model: gpt-5.6-sol
provider: openai
approval: never
sandbox: read-only
reasoning effort: medium
reasoning summaries: none
session id: 019f99c5-3e5c-7963-bdbe-0aff4f5d39d5
--------
user
You are reviewing the design of a benchmark paper before we commit compute and money to the evaluation. Be adversarial and concrete. I want technical disagreement where you have it, not agreement.

CONTEXT (all verified from the repo you are in, /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo):

The artifact is TLA-AgentBench: it evaluates whether coding agents can translate a natural-language description of a concurrent or distributed protocol into an executable TLA+ specification. Target venue: ACL Rolling Review, main track, long paper (8 content pages, anonymous).

Construction method (artifact-first): every golden spec is an existing, externally maintained TLA+ artifact imported byte-for-byte from a pinned revision. The benchmark never writes protocol transitions. It adds only: a mechanically generated module namespace and observable alias set, finite TLC configs when upstream lacks one, hidden properties derived from upstream invariants, mechanically generated mutants, and a natural-language prompt derived from upstream prose by a curator who has not read the golden spec.

Corpus facts (207 task packages):
- 126 distributed, 81 concurrent, across 12 categories; 207 distinct lineages; 52 upstream repositories.
- Licenses: 195 permissive, 3 GPL-only, 3 CC, 6 pending.
- Median task: 6 imported files, 14.9 KB of TLA+, 192 root-module lines. Prompts: median 457 words (range 163-1636).
- Five fail-closed suitability properties per task (source_record, bounded_execution, task_definition, semantic_validation, evaluator_validation), each satisfied / not_satisfied / unknown. Missing analysis is never an implicit pass.
- Provenance: tlaplus/Examples supplies 83 tasks (40.1%); the wider canonical class is 90 (43.5%); obscure or industrial sources supply 117 (56.5%).

Evaluator design: scoring is behavioral, not textual. Gates include package validity, SANY build, bounded TLC execution, action reachability, positive-trace inclusion and negative-trace exclusion after observable projection, hidden safety invariants, candidate-level fairness checks, and retained semantic mutants that the candidate must distinguish. The evaluator runs in a network-disabled container and is never mounted during generation.

THE PROBLEM: a complete evaluator package (13-26 hidden checks, 40+ audited traces, 12+ retained mutants, up to 8 fairness lassos, 30-46 files) exists for only 6 of 207 tasks. Another 20 tasks have a satisfied semantic-validation record but no evaluator package. The 34 per-task scripts that built the existing 6 packages were deleted in a refactor and must be rebuilt as one general command to grow the set.

WORSE: all 6 evaluator-complete tasks come from tlaplus/Examples, the most contaminated slice. Their golden specs are public and plausibly in the training data of every model we plan to evaluate.

PLANNED EVALUATION: 4 agents (Claude Code with claude-opus-5 and claude-sonnet-5; Codex CLI with gpt-5.6-sol and gpt-5.6-terra), 3 seeds each, under an official per-run budget of 5400 s wall clock, 20 M tokens, 300 tool calls, 8 CPUs, 16 GB. Two tiers: Tier 1 = fully scored on evaluator-complete tasks; Tier 2 = build/execution/interface gates on the 20 semantically validated tasks.

QUESTIONS. Answer each with a clear position and your reasoning. Number your answers.

1. Is a 6-task fully-scored tier publishable at ACL main track if the wider tier covers 20-26 tasks? What is the minimum Tier-1 size you would accept as a reviewer, and why that number?
2. Given all 6 Tier-1 tasks are from a public corpus, what is the strongest contamination control we can actually run? Rank the options: (a) grow Tier 1 with obscure/industrial sources only, (b) measure memorization directly by prompting for the upstream module verbatim, (c) lexical n-gram overlap between candidate output and the public golden spec, (d) a held-out private split, (e) report contamination as a limitation and move on.
3. Is "artifact-first construction, never write protocol transitions" a real contribution or just careful engineering? What would make it a contribution a reviewer cites?
4. The five-property fail-closed record is unusual for a benchmark. Is that a paper-worthy contribution, a methods detail, or appendix material?
5. What is the single result that would make this paper accepted, and what is the single result that would make it rejected? Be specific about numbers.
6. If agents score near zero on every Tier-1 task, is the paper still publishable? What analysis turns a floor result into a contribution?
7. What am I not asking that I should be?

Keep it under 1200 words. Do not write code. Do not edit any file.
codex
I’ll test the proposed paper against benchmark-validity and ACL-review standards, with special attention to statistical power, contamination, and what Tier 2 can and cannot support. I’ll inspect the current policy documents only; I will not edit files.
exec
/bin/zsh -lc "sed -n '1,240p' CONTRIBUTING.md && sed -n '1,260p' docs/ARCHITECTURE.md && sed -n '1,300p' docs/DATASET.md && sed -n '1,320p' docs/HARNESS.md" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 0ms:
# Contributing

This project evaluates offline agents that translate natural-language
descriptions of concurrent and distributed protocols into TLA+.
Correctness, reproducibility, source records, and evaluator isolation matter more
than source-level similarity — please read `docs/DATASET.md` and
`docs/HARNESS.md` before curating tasks or touching the evaluator.
`docs/ARCHITECTURE.md` has a diagram and walkthrough of how the pieces fit
together.

## Getting started

- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/) are required.
- Install dependencies: `uv sync --extra dev`.
- Run tools and tests through `uv run`, e.g. `uv run pytest tests/test_intake.py`.
- Fetch the pinned TLA+ Tools 1.7.4 JAR with `./scripts/fetch-tools` when a
  test or command needs TLC (or point `TLAPLUS_JAR` at an existing copy).

## Before opening a PR

- Run the narrowest relevant test while iterating, then run `uv run pytest`
  before finishing a broad Python change.
- Validate any task package you touched:
  `uv run tlabench validate-task dataset/tasks/<task>`.
- Do not launch broad model-checking or container runs unless
  the change requires them — these are intentionally expensive. State
  clearly in the PR description which expensive checks were skipped.
- Synchronize task properties with `uv run tlacurator sync-properties`.
- Synchronize task dossiers with `uv run tlacurator sync-rationales`.
- Regenerate `dataset/metadata.yaml` with
  `uv run tlacurator build-metadata`. Never hand-edit this file.
- Update the figures if you made an architecture-level change. See
  [Architecture-level changes](#architecture-level-changes).

## Change rules

- Preserve an executable upstream TLA+/PlusCal transition system. Never
  invent protocol transitions, invariants, repairs, or finite bounds to make
  a source qualify.
- Treat `dataset/tasks/<task>/upstream/` as byte-for-byte imported artifacts.
  Do not reformat or hand-edit them.
- Keep source commits immutable and complete; new dependencies need pinned
  revisions, exact paths, hashes, and license records.
- Preserve fail-closed validation — missing, stale, ambiguous, or
  unsupported records stay an error, not a permissive default.
- Keep property meanings distinct. A bounded execution is not semantic
  validation. An infrastructure failure is not a protocol failure.
- Prefer small, reviewable changes. Add or update tests for behavior changes
  and avoid unrelated cleanup in the same patch.
- Follow the existing Python style: type annotations, `pathlib.Path`,
  deterministic ordering, explicit validation errors, and UTF-8 text I/O.

## Security and privacy

- Run untrusted submissions only through the provided network-disabled
  container sandbox.
- Never expose or mount private checks in an agent-generation environment.
- Public output must not leak private TLC traces, hidden module names,
  private evaluator paths, credentials, tokens, or local machine details.
- Do not weaken hash, path-traversal, symlink-escape, resource-limit, or
  redaction checks.

## Architecture-level changes

Most PRs are local: a new task package, a bug fix, a test, a doc update.
Some PRs instead change how the system's major blocks relate to each other —
see `docs/ARCHITECTURE.md` for the dataset construction and evaluation
workflows.

**Your PR description must say whether it contains an architecture-level
change.** As a guide, a change is architecture-level if it does any of the
following:

- changes a trust boundary (what the agent-under-test can see or reach, what
  the evaluator sandbox can access, network isolation, credential handling);
- changes what crosses a package boundary or in which direction;
- changes the meaning or required records of a task property;
- changes property filtering or the generated dataset metadata;
- changes the CLI's command surface, the evaluator image/sandbox contract,
  or the generated dataset metadata schema in a way other tooling depends on.

If the answer is **yes**, use the "Architecture-level change" section of the
PR template to describe the change and justify why it's necessary — what
alternative you considered, and why a narrower, local change would not do.
Reviewers will weight these PRs more heavily; expect a slower review than a
task-package or bug-fix PR.

**An architecture-level change must also update the figure.**
`docs/ARCHITECTURE.md`, `docs/DATASET.md`, and `docs/HARNESS.md` each show a
figure of the blocks and the boundaries. If your change adds, removes,
renames, or reroutes a block, an edge, or a boundary in a figure, edit the
related `docs/assets/*.dot` source. Then regenerate the SVG and the PNG. Each
document has an "Update the diagram" section with the exact commands. Correct
the text that describes the figure. Commit the `.dot` file, the SVG, and the
PNG in the same PR.

If you are not sure whether your change qualifies, say so in the PR and
describe what boundary or block you touched — err on the side of flagging
it.

## Handoff

Summarize changed files, the behavioral or policy impact, and the exact
checks run. Call out expensive checks not run, generated artifacts that may
need refreshing, and any remaining source or security risk.
# Architecture

TLA-AgentBench has two pipelines. One pipeline generates a dataset. The other
pipeline evaluates an agent on that dataset.

![TLA-AgentBench architecture](assets/architecture.svg)

Read the upper panel from the external repository to the versioned dataset.
Read the lower panel from the experiment plan to the aggregate score. The
harness creates one independent run for each selected task and seed. The green
area is visible to the agent. The red area stays hidden until the agent exits.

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

- A **source** is an external and immutable upstream artifact.
- A **source record** contains the source ID, lineage, license, paths, and
  hashes.
- A **wrapper** adapts an upstream module without a semantic change.
- A **validated transition system** is a pinned upstream root that passed every
  admission check and one bounded execution. Only a validated transition system
  can become a task.
- A **golden spec** is the source-grounded specification in the private
  evaluator.
- A **check** is one executable evaluator operation.
- A **record** is a hash-linked file or result that supports a property.
- A **candidate** is the frozen agent submission.
- The **oracle** is the authoritative scoring procedure. It uses TLC to check
  bidirectional refinement between the candidate and the golden spec.

Do not use `oracle` for the golden spec, a curator check, or an Apalache check.
Do not use `evidence` or `provenance` as schema terms.

## 1. Generate a dataset

The `tla_dataset_curator` package and the `tlacurator` command build the
dataset.

The raw data comes from external repositories found through source discovery
and the curator source catalog. Each task pins an exact commit, executable TLA+
or PlusCal root, dependency closure, configuration, source document, and
license. The importer copies these files byte-for-byte to
`dataset/tasks/<task_id>/upstream/` and records their SHA-256 hashes.

The curator builds five parts for each task package:

- The source ledger contains the imported files, paths, and hashes.
- The curator dossier records the rationale and source-to-prompt grounding.
- The public task contract contains the prompt, interface, and optional public
  files.
- The analysis directory contains records for the dataset properties.
- The private evaluator contains checks, the golden spec, traces, and
  mutants.

The curator runs the golden checks and evaluator audits. These records
determine five property states in `task.yaml`. The metadata builder collects
the task manifests into the hash-linked index in `dataset/metadata.yaml`. It
does not compute one general readiness state.

```sh
uv run tlacurator admit-source inventory.yaml \
  --checkout /path/to/upstream-checkout --output dataset/tasks/<task_id>
uv run tlacurator sync
```

### The curation-time independence boundary

The dataset pipeline has its own trust boundary. It is not the same boundary as
the agent/evaluator split in the harness. It separates the golden-spec work
from the prompt work:

- One curator constructs the golden spec from the pinned source. A second
  curator checks each initial state, transition, assumption, and property. A
  third curator adjudicates each disagreement.
- The curator freezes the golden spec. Only then does a different curator write
  the prompt.
- The prompt author derives the prompt from upstream prose. The author records
  a source-to-sentence mapping. The author does not read the golden spec, the
  TLA+ comments, or the module identifiers.

This boundary makes the prompt an independent statement of the protocol. A
prompt written from the golden spec describes the answer, not the problem. The
oracle then measures transcription, not specification.

The boundary also protects the contamination controls. Opaque observable
aliases and hidden module names have no value if the prompt author copies the
upstream names.

The source-to-sentence mapping records the boundary. Each prompt requirement
maps to one upstream sentence. The mapping shows that the prompt comes from
prose. It does not show that the prompt alone determines the golden spec.

Benchmark results show prompt sufficiency after release. A prompt that only a
golden-spec reader can satisfy makes every submission fail. Examine such a
prompt before you call the task hard.

Read `docs/DATASET.md` for the dataset rules. It records the curator roles, the
freeze rule, and the required prompt sections.

## 2. Evaluate an agent

The `tla_agent_bench` package and the `tlabench` command run the benchmark.

The evaluation plan records the dataset metadata hash, property filters,
agent, model, seeds, and agent budgets. The batch planner uses the property
filters to select task packages. It creates one run slot for each selected
task and seed.

For each slot, the runner creates a random workspace outside the repository. The
agent sees only the prompt, public files, quick reference, and brokered TLA+
tools. The tools run in a separate network-disabled container.

An **executor** invokes the agent. One executor holds one agent CLI, one model,
and one reasoning effort. It builds the command line, reads the event stream of
that CLI, and reports the token and tool counts. The supervision loop is the
same for every executor. It writes the trajectory, stops the agent at the first
exceeded budget, and returns an execution record. The execution record states
what the agent did. It makes no benchmark claim.

The `src/tla_agent_bench/executor/` package holds this component. Its
`__init__.py` states the whole public interface. The rest of the harness uses
only those names. To support a new agent CLI, add one module in that package
and one registry entry. The run modes, the workspace, and the scorer do not
change.

The agent writes one candidate for that slot. After the agent exits, the
runner freezes the candidate and mounts the private evaluator. The scorer runs
the ten mandatory gates in a network-disabled container. It writes digests,
usage, eligibility, a redacted gate summary, and the verdict to
`results/<run>/run.json`.

The aggregator waits for three distinct eligible seeds for each task. It then
reports mean pass@1, pass@3, a confidence interval, and the required
breakdowns.

```sh
uv run tlabench run-task-batch \
  --metadata dataset/metadata.yaml \
  --require source_record=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
```

Read `docs/HARNESS.md` for the evaluator rules.

## System boundaries

- The benchmark harness does not import the curator package.
- The harness imports the private evaluator only through
  `tla_agent_bench.evaluator`.
- The `tla_agent_bench.tla` substrate does not import the evaluator. The
  agent-facing probe uses that substrate during generation.
- The curator who writes a prompt does not read the golden spec for that task.
- The agent cannot read private evaluator data during generation.
- The scorer starts only after the agent process exits.
- An evaluation result never changes the dataset or its property filters.

## Location map

| Location | Purpose |
|---|---|
| `src/tla_dataset_curator/sources/catalog.yaml` | List major candidate upstream repositories. |
| `src/tla_dataset_curator/` | Generate and audit the dataset. |
| `src/tla_agent_bench/` | Run agents and evaluate candidates. |
| `src/tla_agent_bench/executor/` | Invoke one agent CLI, stage its workspace, and supervise its budgets. |
| `src/tla_agent_bench/tla/` | Parse TLA+ and run the pinned TLA+ Tools. |
| `src/tla_agent_bench/evaluator/` | Score a frozen candidate against private data. |
| `dataset/tasks/<task_id>/upstream/` | Store the immutable imported source. |
| `dataset/tasks/<task_id>/analysis/` | Store records for dataset properties. |
| `dataset/tasks/<task_id>/evaluator/` | Store private checks, traces, mutants, and the golden spec. |
| `dataset/tasks/<task_id>/` | Store one task package and its records. |
| `dataset/metadata.yaml` | Index task properties for selection. |
| `results/` | Store run and evaluation records. |

## Figure design basis

The figure follows patterns from executable agent benchmarks. SWE-bench shows
the raw-source filter pipeline. AppWorld separates task input, state, private
evaluation data, and golden validation. OSWorld and AndroidWorld show the
agent-environment loop and the post-run evaluator. Tau-bench marks the data
that the agent can and cannot see. CORE-Bench uses the candidate as the
handoff from execution to evaluation.

Read the [literature review](../reaper-workspace/notes/literature.md) for the
paper list and the figure analysis.

## Update the diagram

Update the figure in the same PR as the change. This is necessary when a
change adds, removes, renames, or reroutes a block, an edge, or a boundary in
the figure. `CONTRIBUTING.md` gives the full test for an architecture-level
change.

Edit `docs/assets/architecture.dot`. Then run:

```sh
dot -Tsvg docs/assets/architecture.dot -o docs/assets/architecture.svg
dot -Tpng -Gdpi=150 docs/assets/architecture.dot \
  -o docs/assets/architecture.png
```

Correct the text that describes the figure. Commit the `.dot` file, the SVG,
and the PNG together.
# Dataset curation

This document covers the dataset strategy, the dataset properties, the source
admission rules that populate them, the task-package schema, and the curator
workflow. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first for the terms and
the two-pipeline overview.

![Dataset curation pipeline](assets/dataset.svg)

Read the left column as the two ingestion stages and the release gate. Read the
right column as the record that each artifact writes. A property states
suitability. A status states work progress. A `--require` filter reads only the
properties. The purple band marks the freeze: the curator who writes the prompt
never reads the golden spec. The green gate adds no artifact, so a failure
there returns the task to stage 2.

## Contents

- [1. Artifact-first strategy](#1-artifact-first-strategy)
- [2. Dataset properties](#2-dataset-properties)
- [3. Source admission rules](#3-source-admission-rules)
- [4. Task-package schema](#4-task-package-schema)
- [5. Curator workflow](#5-curator-workflow)
- [Update the diagram](#update-the-diagram)

## 1. Artifact-first strategy

TLA-AgentBench does not scale by independently writing protocol transition
systems. Every scored golden spec must be grounded in an executable
TLA+/PlusCal specification authored and maintained outside this benchmark.

The benchmark may add only:

- a mechanically generated module namespace and observable wrapper;
- finite TLC configurations when the upstream project supplies another model
  checker or no runnable configuration;
- hidden properties obtained from upstream invariants, assertions, bug
  reports, refinement relations, or executable histories;
- mechanically generated mutants;
- a structured natural-language prompt derived from an upstream paper,
  design document, README, RFC, implementation documentation, or issue.

Curators may not invent or repair protocol transitions. If an upstream model
does not execute or lacks enough operational detail, record the applicable
property as `not_satisfied`. Do not complete the model.

### Why this is sustainable

The unit of curation becomes an existing, reviewed specification root plus its
dependency closure, documentation, configurations, and properties. Curation
is then dominated by source checks, packaging, bounded execution, prompt
derivation, and hidden-test generation instead of protocol reimplementation.

This also improves construct validity. The hidden golden spec represents another
project's time-tested design artifact, not one benchmark curator's
interpretation of a paper.

### Verified source landscape

The curator source catalog is
[`src/tla_dataset_curator/sources/catalog.yaml`](../src/tla_dataset_curator/sources/catalog.yaml).
It records each major repository, its license policy, and its dataset role.
Run `uv run tlacurator list-sources` to validate and print the catalog.

Each task manifest pins the exact commit, paths, hashes, and license records
for the source that it imports. The catalog does not replace those task-level
source records.

GitHub's repository search currently indexes roughly 1,415 repositories whose
dominant language is TLA. Among the top 100 results, 97 are non-fork and
unarchived, 52 report a permissive license, and 47 were pushed since 2024.
This long tail must be mined with strict license, configuration,
documentation, execution, and lineage-deduplication gates.

A few existing corpora informed this landscape but are not reused directly:
[FormaLLM](https://github.com/LUC-AI4FM/FormaLLM) contains 205 modules
extracted from TLA+ Examples and is useful ingestion tooling and a
contamination fingerprint, but contributes no new lineages.
[FM-Alpaca](https://huggingface.co/datasets/fm-universe/FM-alpaca) and
[FM-Bench](https://huggingface.co/datasets/fm-universe/FM-bench) contain TLA
slices derived mainly from TLA+ Examples, and their distilled prompts must not
be reused for private tasks.
[phanerozoic/TLA-Plus](https://huggingface.co/datasets/phanerozoic/TLA-Plus)
provides a structured declaration/dependency index for the 408 Examples files
but no new semantic roots. SysMoBench contributes implementation traces and
conformance machinery, but its public prompts are too contaminated for direct
reuse as private tasks.

### Ingestion pipeline

The first pass is deliberately breadth-first. It records source-backed tasks
and their property states. The fast checks cover a reusable license, a pinned
executable root, sufficient documentation, one bounded execution, a
rationale, and lineage deduplication. Later work adds transform attestations,
trace corpora, mutants, liveness counterfactuals, and expert review. Each
result updates one task property. No agent score changes these properties.

The pipeline has two stages.

1. **Admit and validate the source.** Find repositories through the curated
   catalog and the GitHub API. Record a `not_satisfied` property for forks,
   mirrors, generated LLM specs, missing licenses, and isolated snippets
   without stable documentation. Pin the repository, commit, root module,
   dependency closure, configuration, license, and upstream prose. Classify
   semantic roots. Helper, model-check, and refinement modules do not qualify.
   Reproduce the upstream SANY/TLC/Apalache/TLAPS result inside the bounded
   budget. Generate the benchmark namespace and the opaque observable aliases
   mechanically. The upstream transition relation remains byte-identical.

   The stage outputs a validated transition system. A root becomes eligible to
   become a task only after it passes all of stage 1.

2. **Construct the task.** Build three artifacts around the validated
   transition system:

   - *The golden spec.* Curator A writes it from the pinned root. Curator B
     checks every initial state, transition, assumption, and property. Curator
     C adjudicates each disagreement. Run the abstraction soundness audit.
     Freeze the golden spec.
   - *The prompt and the observable interface.* A curator who has not read the
     golden spec writes them from upstream prose, under a recorded
     source-to-sentence mapping. Do not use TLA comments, TLA identifiers,
     pseudocode, citations, protocol names, or module names.
   - *The evaluator package.* Build it from the frozen golden spec: three
     finite configurations, the positive and negative trace corpus, the
     retained mutants, the hidden checks, and the fairness lassos.

   The freeze separates the first artifact from the second. Read
   [Independent construction](#independent-construction) for the curator roles
   and [Evaluator records](#evaluator-records) for the required counts.

A release gate closes stage 2. The gate adds no artifact. It confirms that the
task is already complete. Read [Release gate](#release-gate) for the checks.

Record the result of each check in the applicable task property. Do not derive
one general ready state.

The pipeline writes one task package at `dataset/tasks/<task_id>/`. Stage 1
creates the package. Stage 2 fills it in place. Only `dataset/metadata.yaml`
comes after the pipeline.

### Task identity and variants

A distinct lineage requires a different upstream operational algorithm.
Multiple files, configurations, or refinements of one algorithm do not create
new lineages.

A non-lineage variant is allowed only when it already exists upstream as:

- a historical semantic commit;
- a documented protocol version or KIP/RFC;
- a correct/buggy pair retained by the project;
- a refinement level with a materially different transition boundary;
- an upstream fault, delivery, fairness, or consistency-mode model.

Benchmark authors will no longer invent semantic variants.

### Contamination control

Public golden specs are unavoidable under an artifact-first policy. Private tasks
therefore use:

- obscure and industrial sources in addition to canonical examples;
- opaque task IDs and mechanically generated observable aliases;
- prompts derived independently from prose rather than TLA comments;
- no protocol title, repository, authors, DOI, module names, or distinctive
  identifiers in agent-visible material;
- offline evaluation and hidden source/path metadata;
- lexical matching against public specs and papers;
- hidden properties, traces, configs, and upstream bug/fix distinctions.

Canonical teaching corpora are reserved primarily for public development and
anchor tasks.

### Capacity conclusion

The verified named sources provide roughly 100 defensible roots before the
GitHub long tail is fully audited. Unverified ledger slots remain explicit
gaps. Property filters can select a fixed allocation when an experiment needs
one. Agent scores do not replace tasks or change source admission. Models
written by curators remain prohibited. Cosmetic helper or configuration
duplication also remains prohibited.

## 2. Dataset properties

Every task declares five compact dataset-suitability properties in
`task.yaml`. The generated `dataset/metadata.yaml` collects these properties
for filtering. The metadata does not classify a task as ready or not ready;
different experiments can require different property values, and the
[source admission rules](#3-source-admission-rules) below explain what
populates each one.

Each property takes one of three states:

- `satisfied`: current hash-linked analysis supports the property;
- `not_satisfied`: current analysis shows that the property does not hold; or
- `unknown`: the required analysis is absent or incomplete.

Missing analysis is always `unknown`. It is never an implicit pass.

| Property | Meaning | Analysis location |
|---|---|---|
| `source_record` | The pinned source, license, and imported file hashes are present. | `task.yaml` (`source_record`, `local_files`) |
| `bounded_execution` | The pinned source has a recorded bounded execution result. | `analysis/bounded-execution.yaml` |
| `task_definition` | The prompt and observable interface are present. | `prompt.md`, `interface.yaml` |
| `semantic_validation` | The semantic contract passed exact bidirectional source identity. | `analysis/semantic-validation/contract.yaml`, `analysis/semantic-validation/config.cfg`, `analysis/semantic-validation/identity.yaml` |
| `evaluator_validation` | The evaluator package and its machine audit records are complete. | `evaluator/checks.yaml` and the rest of `evaluator/` |

Detailed counts and findings stay in the referenced analysis. They do not
become more top-level properties. Every `RATIONALE.md` contains a generated
table of these records and a generated list of open gaps; these sections
summarize the current machine records but do not replace them. Synchronize
them with `uv run tlacurator sync`.

Every `task.yaml` records the five properties directly:

```yaml
dataset_properties:
  source_record: satisfied
  bounded_execution: satisfied
  task_definition: satisfied
  semantic_validation: unknown
  evaluator_validation: unknown
```

Do not edit these values without a supporting record. Synchronize the property
states, the rationale records, and the dataset metadata with one command:

```sh
uv run tlacurator sync
```

Use `uv run tlacurator sync --check` in CI. The command reports every stale
generated record, not only the first one.

An experiment selects tasks with one `--require` option per required property:

```sh
uv run tlabench run-task-batch \
  --require source_record=satisfied \
  --require task_definition=satisfied \
  --require semantic_validation=satisfied \
  --agent codex \
  --dry-run
```

The options form a conjunctive filter. Omit all `--require` options to select
all tasks. The batch plan records the metadata hash and the exact filter.

## 3. Source admission rules

This section explains how we record whether an open-source TLA+ project can
support a benchmark task. A repository is not ready just because it contains
a `.tla` file; a benchmark task needs enough upstream records to run,
understand, and redistribute the model without adding new protocol logic.

The rules protect three parts of the benchmark:

1. **Correctness:** the golden spec must describe the upstream algorithm.
2. **Reproducibility:** another team must be able to run the same model.
3. **Legal release:** we must be allowed to publish the required files.

Do not assign one readiness level to a task. Each of the checks below records
its result in one of the five [dataset properties](#2-dataset-properties)
above, using the same `satisfied` / `not_satisfied` / `unknown` states. An
experiment selects the exact property states that it needs.

### Required checks and their reasons

#### 1. Explicit license

**Rule:** The exact source revision must contain a license that allows the
required use and redistribution. Set `source_record` to `not_satisfied`
when a repository has no license.

**Reason:** Public GitHub access does not grant redistribution rights. The
benchmark must ship or privately store the golden spec, configuration, dependency
files, and license notice. Guessing the license creates release risk.

**Records:** License identifier, path, URL, and file hash.

#### 2. Executable TLA+ or PlusCal root

**Rule:** The project must provide a complete TLA+ module, or PlusCal source
that translates with the pinned translator. Pseudocode, proof fragments, and
partial modules do not satisfy this check.

**Reason:** A partial model would force us to write missing protocol behavior.
That would change the source and make the source record incorrect.

**Records:** Root module path, module name, and source hash.

#### 3. Complete dependency graph

**Rule:** Every non-standard module needed by SANY and TLC must exist at a
pinned revision. Module names and flattened file names must be unique.

**Reason:** Missing or changing dependencies can change semantics and make the
result impossible to reproduce.

# Benchmark harness

This document covers the scoring contract, evaluator security, the current
evaluator image pin, and Inspect integration. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first for the terms
and the two-pipeline overview.

![Benchmark harness run](assets/harness.svg)

The figure shows three blocks side by side. The dataset on the left supplies
one task package per task. Each package has a public part and a private part.
The harness in the middle drives the run and holds the evaluator. The agent
under test is on the right.

The harness opens one run slot per task and run seed. In each slot the harness
gives the agent the public part (1), observes the returned output (2), sends the
frozen output to the evaluator (3), and records the verdict (4). Then it opens
the next slot (5). The harness gives the private part to the evaluator only, and
only after it freezes the candidate.

## Contents

- [1. Scoring contract](#1-scoring-contract)
- [2. Evaluator security](#2-evaluator-security)
- [3. Current evaluator image](#3-current-evaluator-image)
- [4. Inspect integration](#4-inspect-integration)
- [Update the diagram](#update-the-diagram)

## 1. Scoring contract

The headline score is the percentage of tasks passing all mandatory gates.
Absence of a configured mandatory gate fails the task. Hidden evaluator
properties are authoritative; candidate-authored `Safety` and `Liveness`
operators are diagnostic inputs, never a bypass.

The oracle is the authoritative scoring procedure. It uses TLC to check
bidirectional refinement between the candidate and the golden spec. The
golden spec is an input to the oracle. It is not itself an oracle.

### Gates

1. Package/build: safe package and SANY.
2. Execution: small, medium, and edge configurations terminate in budget.
3. Non-vacuity: non-stuttering behavior and required phases/actions are reachable.
4. Positive inclusion: intended hidden witnesses are admitted.
5. Negative exclusion: near misses and source mutants are rejected.
6. Under-specification: the candidate accepts the bounded golden behavior.
7. Over-specification: the golden spec accepts the projected candidate behavior.
8. Safety: hidden invariants hold.
9. Liveness: hidden temporal checks agree across fair and designated unfair cases.
10. Robustness: permutations and allowed finite-scope changes preserve verdicts.

A submission is direct TLA+. The benchmark has no PlusCal submission mode and
no translation step. The package/build gate generates a `CandidateInterface`
module and runs SANY over every required action at its declared arity and every
required operator, so a wrong arity fails the package.

The executable check format maps each check to a gate and an expected TLC
outcome. An expected invariant or temporal violation is useful for hidden
reachability tests; it counts as a successful evaluator check only when the
correct violation marker appears.

Every TLC invocation enforces its own declared timeout. The networkless Docker
wrapper computes a separate aggregate containment deadline from the sum of all
sequential private checks, trace replays, and possible bounded-refinement
stages, with translation and cleanup margin. This outer deadline is not a
second fixed per-task scoring budget and must never be shorter than the
declared inner work.

The task's small configuration and the golden spec must still exhaust
within the declared small-stage limit. Evaluator-generated bidirectional
refinement modules compose the candidate and golden transition systems in one
TLC model, so each such composition receives a derived timeout equal to twice
the declared small-stage limit. This derived allowance does not relax the
candidate's execution gate or the task's two-minute small-scope acceptance
criterion.
The host `--workers` setting is forwarded into the container and applied to
every TLC stage; allocating CPUs to the container without forwarding this
setting would silently leave TLC single-threaded and make declared stage
timeouts depend on the invocation path.

For private scored tasks, the evaluator also loads the audited 20-positive and
20-negative trace corpus automatically. It generates a synchronized monitor
for each action sequence. Positive traces must reach completion while allowing
arbitrary candidate auxiliary state; negative traces must remain unreachable.
These 40 checks are added to the inclusion/exclusion gates and cannot be
disabled by a task's fixed check list.

When `evaluator/golden/Solution.tla` contains only observable state, the evaluator
also checks the candidate's exhaustive-small safety behavior
(`Init /\ [][Next]_vars`) as a temporal refinement of that frozen golden spec. This
rejects extra behavior that happens to preserve the current hidden invariants.
The refinement deliberately excludes each model's fairness conjunct: liveness
and fairness are scored by gate 9, and comparing full `Spec` operators can turn
an extra enabled candidate action into a spurious reverse-refinement failure.
TLC cannot model-check temporal existential hiding,
so when the golden spec declares auxiliary state this forward-refinement subcheck is
explicitly reported as skipped and neutral; projected negative traces plus
task-specific exhaustive hidden checks remain authoritative. If the candidate
declares exactly the required observable variables, the evaluator checks
reverse refinement as well, rejecting omitted golden behavior exhaustively.
Candidates with auxiliary variables retain their right to a different internal
representation. The scorer checks golden behavior inclusion through the
projected positive trace basis rather than by forcing an invalid one-to-one
auxiliary-state mapping.

Curator temporal fixtures conventionally name their state tuple `HiddenVars`.
Before TLC runs a private fixture, the evaluator expands that tuple to every
variable declared by the candidate. This preserves candidate auxiliary state
across fixture stuttering steps; otherwise a correct model with an extra
history variable can fail because the private temporal specification leaves
that variable unspecified. Fixture initial predicates must still begin from
candidate `Init` (or otherwise initialize the full candidate state).

### Repeated runs

Report mean pass@1 across three fixed seeds as the primary result. Report
pass@3 separately. Confidence intervals use the implementation in
`statistics.py`, which resamples lineages and run seeds hierarchically.
Breakdowns must include domain, safety/liveness, source kind, difficulty, and
weak-memory status.

Every result records digests of both the exact task package and submission.
Public result payloads must include only those digests, redacted gate summaries,
and resource metrics. The local development scorer includes check IDs for debugging; the
leaderboard service must strip them, evaluator filenames, regular expressions,
and counterexample states.

`tlc_distinct_states` sums only completed exhaustive TLC explorations. Partial
counts from invariant or temporal counterexamples and counts from simulation
checks remain in private gate diagnostics but are excluded from the aggregate:
parallel TLC may discover the same counterexample after different numbers of
states, so including those partial counts makes otherwise identical redacted
results nondeterministic.

Curators may set `strategy: simulate` on a hidden check and must then provide a
fixed seed, trace count, and depth. These parameters are recorded in local
diagnostics. `cross_check_with_apalache` supports an optional Apalache 0.57
check on compatible specifications. This check is not a gate. It never
replaces a TLC gate.

### Run protocol

Use the supervised CLI runner for every official trajectory:

```sh
uv run tlabench run-agent dataset/tasks/anonymous-001 \
  --agent codex --model gpt-5.6-sol --run-seed 1

uv run tlabench run-agent dataset/tasks/anonymous-001 \
  --agent claude --model claude-fable-5 --effort high --run-seed 1
```

An executor holds one agent CLI, one model, and one reasoning effort. The
`--agent` option selects the executor. The `--model` and `--effort` options
override the defaults of that executor. The runner records all three values in
`run.json`. Omit `--effort` to use the default for the agent: `max` for Codex
and `high` for Claude.

The runner provides only the public task, quick reference, and pinned TLA+
Tools. It creates an anonymous workspace outside the repository and places the
model process under the recorded `seatbelt-repository-deny-v1` profile, which
denies every repository read and write. The workspace is copied into the result
record only after the model exits. SANY and TLC calls are brokered
into a separate container with `--network none`, 8 CPUs, 16 GB RAM, and no
capabilities.

The benchmark does not gate a run on host capacity. The container CPU and
memory settings are a declared runtime profile, not a scored limit and not an
eligibility criterion. The harness limits only agent behavior: wall-clock time,
tokens, and tool events. Give the Docker daemon enough capacity for the
declared profile before you start a batch.

Post-generation scoring forwards the same declared CPU limit as the TLC
worker count inside the evaluator container; it does not silently revert
official agent submissions to the scorer's one-worker library default. The
wall-clock and tool-event limits are supervised live. The 250,000-token limit
is an official accounting limit, not hard token isolation: Claude usage is
observable and enforceable only between model invocations, while Codex
reports authoritative usage only in the terminal `turn.completed` event. A
Codex run can therefore exceed the limit before the runner can observe it.
Each `run.json` records `token_enforcement` as `per_invocation` or
`post_hoc`; older records default to `unrecorded`.

An official run must have all of the following:

- exact requested model, reasoning effort, and CLI version recorded;
- exact filesystem sandbox profile recorded;
- successful CLI terminal event and exit code zero;
- final usage record present;
- all three budgets satisfied;
- valid declared submission package;
- separate evaluator result.

Provider capacity failures and missing provider responses are ineligible and
must be rerun with the same model and run-seed slot. Budget terminations,
malformed packages, and semantic failures are eligible failed attempts and
remain in the denominator. No failure is silently replaced by a fallback
model.

Use `tlabench summarize-agent-runs RESULTS` to audit eligibility. A task
enters the official mean pass@1 only after three distinct eligible run seeds
exist. Store run records under `results/`. Every batch result records the
dataset metadata hash and the exact property filter from its plan. Only
semantically eligible runs enter the denominator. An agent score cannot change
the selected task set.

## 2. Evaluator security

Generation and scoring are separate trust domains. The agent sees only the
prompt, public task data, local documentation, and toolchain. Private modules
are mounted only after generation has ended.

On the supported macOS baseline host, generation occurs in a randomly named
temporary workspace outside the repository. The model CLI is a child of
`sandbox-exec` using `seatbelt-repository-deny-v1`, which denies all repository
reads and writes even when the model invokes an absolute shell path. A baseline
run without this recorded profile is ineligible. Other operating systems must
provide an equivalent external filesystem sandbox; the runner refuses to label
an unsandboxed run official.

Untrusted scoring uses the container profile in `docker/compose.yaml`: no
network, read-only root filesystem, all Linux capabilities dropped, no new
privileges, 256-process limit, 8 CPUs, 16 GB RAM, and an isolated temporary
filesystem. Production deployment must additionally enforce a 90-minute wall
clock limit, 20,000,000 model-token safety ceiling, and 300 agent tool calls
outside the container.

The harness does not attest host capacity and does not make an official score
depend on it. Host CPU and memory depend on the local toolchain, so they are an
operator concern, not a benchmark property. The declared container profile
above remains the reference environment for comparable TLC stage timings.
Report the host profile with a result set when timings matter.

The 90-minute limit applies to agent generation, not to the trusted
post-generation scorer. The scorer runs many TLC stages sequentially, each
with its task-declared timeout. Its outer Docker deadline is derived from the
sum of those check, trace-replay, and possible refinement limits plus bounded
startup and cleanup margin; it therefore cannot preempt a healthy inner stage.
If that aggregate backstop is reached, the wrapper force-removes the named
Docker container. Killing only the Docker CLI is insufficient because the
daemon-owned evaluator would otherwise continue with private mounts attached.
The requested TLC worker count is an explicit inner scorer argument and is
forwarded through the Docker boundary. The container CPU quota and TLC worker
count are separate controls and both are recorded by the scoring invocation.

The Python validator rejects symbolic links, path traversal, undeclared files,
unexpected file types, incorrect entry modules, and evaluator/submission
filename collisions. A submission may include a byte-identical copy of a
task-supplied public module so that local module resolution works; altered
copies and all private-file collisions are rejected. These checks are defense
in depth and do not replace the container boundary.

The private service must redact evaluator module names, trace states, mutant
identities, hidden regular expressions, and filesystem paths. Persist exact
container digest, evaluator version, agent/model version, seeds, token/tool
usage, and resource limits for reproducibility.

## 3. Current evaluator image

The current evaluator image is:

```text
tla-agent-bench@sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is tagged `tla-agent-bench:local` and
`tla-agent-bench:semantic-current`. It was built on 2026-07-22 from source
commit `f1864b1` (`Preserve config source closure`). The build context
was created with `git archive`, so uncommitted workspace files were excluded.

This pin replaces local image
`sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27`.
The current image includes bounded weak trace comparison for legal auxiliary
state, the task-agent runner, diagnostic resource controls, and deterministic
lifecycle support from committed HEAD.

### Toolchain contents

- Python 3.12.11 slim Bookworm base, digest-pinned in `docker/Dockerfile`;
- Eclipse Temurin Java 21 JRE, digest-pinned in `docker/Dockerfile`;
- TLA+ Tools 1.7.4 with SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`;
- `tla-agent-bench` evaluator installed from the committed `pyproject.toml`
  and `src/` tree.

The build requires network access to fetch the pinned TLA+ Tools JAR. Scoring
uses `docker run --network none`, a read-only root filesystem, dropped
capabilities, a PID limit, and explicit CPU and memory limits.

### Reproduction and inspection

```sh
git checkout f1864b1
docker build -f docker/Dockerfile -t tla-agent-bench:local .
docker tag tla-agent-bench:local tla-agent-bench:semantic-current
docker image inspect tla-agent-bench:local --format '{{.Id}}'
```

The expected inspection result is:

```text
sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e
```

Focused config-binding, semantic-engine, promotion, frontier-freezing, and
lifecycle tests pass at this source revision. The full release suite must run
again after the scored set is frozen.

Historical exact-image Red Belly goldens at task digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`
passed all ten gates with eight TLC workers on the prior pinned image:

- direct TLA+ result SHA-256
  `e0088a992c69bc91268effaba2d642f4d68784844002768f835a0dc94b396b35`;
- genuine PlusCal result SHA-256
  `43f013073fc0b2798059c3d0465aa5de9f99304b36009769a537ee8e1809d7f1`.

That revision still accepted a PlusCal submission mode. The harness now
accepts direct TLA+ only, so the second record above is history, not a current

codex
The central weakness is sharper than “small benchmark”: Tier 1 currently has both low task-level power and perfect confounding between evaluator completeness and source contamination. Tier 2 cannot repair that because its gates do not establish semantic equivalence. I’m checking the repository’s own research notes for any claimed precedent that would weaken or strengthen that conclusion.
exec
/bin/zsh -lc "rg -n \"contamin|memor|private split|benchmark|sample size|power|Tier|semantic|artifact-first\" reaper-workspace docs README.md -g '*.md' | head -n 260" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 0ms:
README.md:19:## Dataset strategy: artifact-first
README.md:21:The benchmark does not write new protocol transition systems. Each scored
README.md:105:  curation, and the benchmark harness.
README.md:119:capabilities, and explicit CPU, memory, and PID limits.
docs/HARNESS.md:52:A submission is direct TLA+. The benchmark has no PlusCal submission mode and
docs/HARNESS.md:120:weak-memory status.
docs/HARNESS.md:167:The benchmark does not gate a run on host capacity. The container CPU and
docs/HARNESS.md:168:memory settings are a declared runtime profile, not a scored limit and not an
docs/HARNESS.md:196:malformed packages, and semantic failures are eligible failed attempts and
docs/HARNESS.md:204:semantically eligible runs enter the denominator. An agent score cannot change
docs/HARNESS.md:229:depend on it. Host CPU and memory depend on the local toolchain, so they are an
docs/HARNESS.md:230:operator concern, not a benchmark property. The declared container profile
docs/HARNESS.md:268:`tla-agent-bench:semantic-current`. It was built on 2026-07-22 from source
docs/HARNESS.md:289:capabilities, a PID limit, and explicit CPU and memory limits.
docs/HARNESS.md:296:docker tag tla-agent-bench:local tla-agent-bench:semantic-current
docs/HARNESS.md:306:Focused config-binding, semantic-engine, promotion, frontier-freezing, and
docs/HARNESS.md:342:the benchmark independent of a specific external-agent package:
reaper-workspace/notes/corpus-statistics.md:50:| concurrent | memory_reclamation | 9 | 4.3% |
reaper-workspace/notes/corpus-statistics.md:53:| concurrent | weak_memory | 6 | 2.9% |
reaper-workspace/notes/corpus-statistics.md:128:| `analysis/semantic-validation/contract.yaml` | 109 |
reaper-workspace/notes/corpus-statistics.md:129:| `analysis/semantic-validation/identity.yaml` | 20 |
reaper-workspace/notes/corpus-statistics.md:133:Note the gap between 109 semantic contracts and 20 identity records. A contract
reaper-workspace/notes/corpus-statistics.md:134:alone does not satisfy `semantic_validation`; the identity record does.
reaper-workspace/notes/corpus-statistics.md:206:`https://lamport.org/tla/wildfire-challenge.zip`: `alpha-memory-barrier`,
reaper-workspace/notes/corpus-statistics.md:207:`alpha-memory-full`, `alpha-memory-llsc`, `alpha-memory-llsc-barrier`,
reaper-workspace/notes/corpus-statistics.md:208:`alpha-memory-load-store`, and `wildfire-cache-coherence`. Do not redistribute
reaper-workspace/notes/corpus-statistics.md:325:`phantom-read-copy-update-memory-safety` (5),
reaper-workspace/notes/corpus-statistics.md:377:| concurrent | memory_reclamation | 9 |
reaper-workspace/notes/corpus-statistics.md:384:38 distributed and 43 concurrent. `weak_memory` has 0 tasks in this subset.
reaper-workspace/notes/corpus-statistics.md:399:| `semantic_validation` | 20 | 0 | 187 | `analysis/semantic-validation/` |
reaper-workspace/notes/corpus-statistics.md:429:semantic_validation | evaluator_validation`. 13 distinct patterns occur.
reaper-workspace/notes/corpus-statistics.md:454:| `source_record`, `task_definition`, and `semantic_validation` satisfied | 20 |
reaper-workspace/notes/corpus-statistics.md:464:| Class | Tasks | `bounded_execution` sat. | `task_definition` sat. | `semantic_validation` sat. | `evaluator_validation` sat. |
reaper-workspace/notes/corpus-statistics.md:472:contamination risk for the current scorable set. Section 5 explains.
reaper-workspace/notes/corpus-statistics.md:476:Public golden specs are unavoidable under the artifact-first policy of
reaper-workspace/notes/corpus-statistics.md:513:these as a contamination fingerprint for the 83 Examples-derived tasks. The
reaper-workspace/notes/corpus-statistics.md:593:headline score computed today therefore measures the most contaminated part of
reaper-workspace/notes/corpus-statistics.md:605:benchmarks. The only numbers in `reaper-workspace/papers/*.md` are publication
reaper-workspace/notes/corpus-statistics.md:607:before the paper cites a number. Do not infer a count from memory.
reaper-workspace/notes/corpus-statistics.md:609:### 6.1 Same-goal benchmarks (10)
reaper-workspace/notes/corpus-statistics.md:645:  most benchmark figures omit provenance and content hashes. TLA-AgentBench
reaper-workspace/notes/corpus-statistics.md:664:- `dataset/tasks/*/analysis/**` (bounded-execution and semantic records);
reaper-workspace/notes/evaluator-generation-scope.md:25:| Input | pinned upstream `.tla` + `analysis/semantic-validation/contract.yaml` | a frozen golden `Solution.tla` |
reaper-workspace/notes/evaluator-generation-scope.md:50:| `extract_projected_trace_basis.py` | 452 | yes, 1 run | Takes `task_id` on the CLI. Reads `task.yaml`, `analysis/semantic-validation/contract.yaml`, `analysis/semantic-validation/config.cfg`, `finite-evaluation-dossier.yaml`. Builds the TLC wrapper module from contract fields alone in `wrapper_text()` — `upstream_module`, `variables`, `config_scope_constants`, `config_scope_operators`, `upstream_init_operator_path`, `upstream_next_operator_path`. No protocol name appears anywhere. |
reaper-workspace/notes/evaluator-generation-scope.md:70:### 2.3 TASK-SPECIFIC — encode protocol semantics (27 files)
reaper-workspace/notes/evaluator-generation-scope.md:267:| **>=20 positive traces** | **Yes, in principle.** `extract_projected_trace_basis.py` plus `select_action_covering_projected_traces.py` produce exactly this from an exhausted graph, with guaranteed per-action coverage. | Two blockers. (i) The pipeline needs `analysis/semantic-validation/contract.yaml`, which describes the *upstream* module, not the golden `Solution.tla`; a golden-spec variant of `wrapper_text()` is needed. (ii) `project_graph` and `enumerate_positive_traces` were **deleted** (section 5). Also the projected state strings must be rewritten into TLA+ expressions — general for `cactus`-shaped values, task-specific for function- or record-valued variables (section 2.3a). |
reaper-workspace/notes/evaluator-generation-scope.md:269:| **>=12 retained mutants** | **Partly.** The token-mutation engine in `generate_source_mutant_suite.py` is general, and non-equivalence is machine-checked against the exact graph. | Three gaps. (i) It requires a PlusCal `BEGIN TRANSLATION` region; a hand-written golden `Solution.tla` has none. (ii) `MutantRecord` requires `kind` from a 12-member `MutationKind` enum, `description`, `changed_assumption`, and `distinguishing_witness` — a token flip cannot supply a semantic kind or an English rationale. (iii) DATASET.md:794 requires a retained **omitted-fairness** mutant, which no token rule produces. The six shipped packages use semantically named mutants (`omit-rm-prepare`, `manager-redecides`, `pass-ignores-black`), each authored as an anchored text substitution with a `count(old) == 1` guard. |
reaper-workspace/notes/evaluator-generation-scope.md:270:| **Hidden safety checks** (`Check.tla`) | **No.** | Entirely human. `ring-credit-termination/evaluator/Check.tla` defines `HiddenCounterSum`, `HiddenPendingSum`, `HiddenTerminated`, `HiddenDetected`, `HiddenSafety`, `HiddenLiveness`, `HiddenSystem`, `HiddenRequiredFairness`, plus four reachability predicates and three alternative fairness specs — 60 lines of protocol semantics. A generator can emit the module skeleton and the `EXTENDS Solution` line, nothing more. |
reaper-workspace/notes/evaluator-generation-scope.md:292:**None of the 20 `semantic_validation: satisfied` candidates has a golden
reaper-workspace/notes/evaluator-generation-scope.md:342:5. Author 12+ semantic mutants: pick the guard or update to break, choose the
reaper-workspace/notes/evaluator-generation-scope.md:356:`audit.yaml` merge) and none of the semantic work.
reaper-workspace/notes/evaluator-generation-scope.md:403:   spec already satisfies the observable API, no semantic contract is needed
reaper-workspace/notes/evaluator-generation-scope.md:470:   alternative fairness specs are protocol semantics. Nothing in the task
reaper-workspace/notes/evaluator-generation-scope.md:475:   semantic judgement. The command may later emit the numeric counters
reaper-workspace/notes/evaluator-generation-scope.md:479:   `distinguishing_witness` are semantic. The token-mutation engine could
reaper-workspace/notes/evaluator-generation-scope.md:489:   the description is a semantic rationale.
reaper-workspace/notes/evaluator-generation-scope.md:496:`properties.semantic_validation.state: satisfied`. The six with a complete
reaper-workspace/notes/evaluator-generation-scope.md:497:evaluator package all carry `semantic_validation: unknown` plus
reaper-workspace/notes/evaluator-generation-scope.md:499:semantic-satisfied tasks are candidates and **none has any `evaluator/`
reaper-workspace/notes/evaluator-generation-scope.md:530:| — | `phantom-read-copy-update-memory-safety` | **no record** | — | — | unknown | 14/5 | none | 1 | 0 | 2 / 421 |
reaper-workspace/notes/evaluator-generation-scope.md:604:interface — three blockers); `phantom-read-copy-update-memory-safety` (**no
reaper-workspace/notes/literature.md:5:Agent benchmark figures usually explain one of three systems. Dataset figures
reaper-workspace/notes/literature.md:69:- A benchmark figure must show what comes from the source and what the
reaper-workspace/notes/literature.md:70:  benchmark author creates. SWE-bench Figure 2 uses named filters. AppWorld
reaper-workspace/notes/literature.md:88:Most benchmark overview figures omit provenance and content hashes. Many also
reaper-workspace/notes/literature.md:94:and repeatability are part of the benchmark contract. The refactored figure
reaper-workspace/notes/clarified-goal.md:5:Write a research paper about TLA-AgentBench, a benchmark that evaluates whether
reaper-workspace/notes/clarified-goal.md:25:1. An artifact-first construction method for formal-specification tasks. Every
reaper-workspace/notes/clarified-goal.md:27:   byte-for-byte from a pinned revision. The benchmark adds a prompt, an
reaper-workspace/notes/clarified-goal.md:35:   retained semantic mutants.
reaper-workspace/notes/clarified-goal.md:42:- **Tier 1, fully scored.** Tasks with a complete evaluator package. Six exist
reaper-workspace/notes/clarified-goal.md:48:- **Tier 2, build and execution gates.** The 20 tasks with a satisfied semantic
reaper-workspace/notes/clarified-goal.md:54:Four agents times three seeds gives 72 Tier-1 runs and 240 Tier-2 runs.
reaper-workspace/notes/clarified-goal.md:60:2. Grow Tier 1. Commit #16 deleted the 34 per-task evidence scripts that built
docs/ARCHITECTURE.md:30:- A **wrapper** adapts an upstream module without a semantic change.
docs/ARCHITECTURE.md:96:The boundary also protects the contamination controls. Opaque observable
docs/ARCHITECTURE.md:113:The `tla_agent_bench` package and the `tlabench` command run the benchmark.
docs/ARCHITECTURE.md:129:what the agent did. It makes no benchmark claim.
docs/ARCHITECTURE.md:160:- The benchmark harness does not import the curator package.
docs/ARCHITECTURE.md:189:The figure follows patterns from executable agent benchmarks. SWE-bench shows
reaper-workspace/papers/2406.12045-notes.md:12:receives a domain policy. The benchmark compares the final database state with
reaper-workspace/notes/evaluation-protocol.md:11:- Wave B (diagnostic): 20 tasks with `semantic_validation: satisfied`,
reaper-workspace/notes/evaluation-protocol.md:38:| `semantic_validation` | 20 | 0 | 187 |
reaper-workspace/notes/evaluation-protocol.md:56:Wave B, the 20 `semantic_validation: satisfied` tasks (all `split: unassigned`):
reaper-workspace/notes/evaluation-protocol.md:64:`phantom-read-copy-update-memory-safety`, `poison-pill-blocking-queue`,
reaper-workspace/notes/evaluation-protocol.md:71:produce an official score. It gives build, execution, and bounded semantic
reaper-workspace/notes/evaluation-protocol.md:84:produce a benchmark score. Their result schemas hard-type `official_pass` to
reaper-workspace/notes/evaluation-protocol.md:162:semantic_score: None = None                 # line 61
reaper-workspace/notes/evaluation-protocol.md:174:`_terminal_semantic()` (`task_batch.py:280-301`) and `run_semantic_sidecar()`
reaper-workspace/notes/evaluation-protocol.md:176:`official_pass` or `semantic_score`. The fail-closed design is deliberate.
reaper-workspace/notes/evaluation-protocol.md:185:| `semantic` | property filter, requires `analysis/semantic-validation/contract.yaml` and `config.cfg` | `evaluate-task-semantics` in a container | `semantic-small.json` |
reaper-workspace/notes/evaluation-protocol.md:197:The `semantic` profile adds a bounded bidirectional refinement comparison
reaper-workspace/notes/evaluation-protocol.md:198:between the candidate and the curator's semantic contract
reaper-workspace/notes/evaluation-protocol.md:199:(`tla/semantics.py:1633`). Its output key is `semantic_pass`
reaper-workspace/notes/evaluation-protocol.md:200:(`tla/semantics.py:1907`) and its `kind` is
reaper-workspace/notes/evaluation-protocol.md:201:`bounded_bidirectional_semantic_refinement_prototype`
reaper-workspace/notes/evaluation-protocol.md:202:(`tla/semantics.py:1904`). It is explicitly a prototype and not an official
reaper-workspace/notes/evaluation-protocol.md:222:else in this repository is a benchmark score.
reaper-workspace/notes/evaluation-protocol.md:357:- `tla-agent-bench:semantic-current` — default `--semantic-image` for
reaper-workspace/notes/evaluation-protocol.md:358:  `run-task-batch --evaluator semantic` (`cli.py:259-262`).
reaper-workspace/notes/evaluation-protocol.md:368:tla-agent-bench:semantic-current   63ec3d7da869
reaper-workspace/notes/evaluation-protocol.md:389:                      evaluate-breadth-semantics,run-breadth-agent,run-breadth-batch,...}
reaper-workspace/notes/evaluation-protocol.md:392:    evaluate-task-semantics --help
reaper-workspace/notes/evaluation-protocol.md:393:tlabench: error: argument command: invalid choice: 'evaluate-task-semantics'
reaper-workspace/notes/evaluation-protocol.md:396:The current harness invokes `evaluate-task-semantics` inside the container
reaper-workspace/notes/evaluation-protocol.md:398:`--evaluator semantic` fails for every slot. The stale image also carries the
reaper-workspace/notes/evaluation-protocol.md:414:docker tag tla-agent-bench:local tla-agent-bench:semantic-current
reaper-workspace/notes/evaluation-protocol.md:425:docker tag tla-agent-bench:local tla-agent-bench:semantic-current
reaper-workspace/notes/evaluation-protocol.md:433:# diagnose-task-candidate, and evaluate-task-semantics.
reaper-workspace/notes/evaluation-protocol.md:444:  --cpus 8 --memory 16g --pids-limit 256 \
reaper-workspace/notes/evaluation-protocol.md:465:  --cpus 8 --memory 16g --pids-limit 256 --cap-drop ALL \
reaper-workspace/notes/evaluation-protocol.md:483:docker run --rm --network none --cpus 8 --memory 16g \
reaper-workspace/notes/evaluation-protocol.md:486:  tla-agent-bench:semantic-current evaluate-task-semantics \
reaper-workspace/notes/evaluation-protocol.md:499:`TLABENCH_GOLD_PROBE_LOCK`), so concurrent semantic evaluations serialize
reaper-workspace/notes/evaluation-protocol.md:787:has_liveness, weak_memory (optional, default false), metrics (optional)
reaper-workspace/notes/evaluation-protocol.md:803:  `weak_memory`.
reaper-workspace/notes/evaluation-protocol.md:834:        "weak_memory": manifest["category"] == "weak_memory",
reaper-workspace/notes/evaluation-protocol.md:871:uv run tlabench score-simple-milestone results/paper-semantic \
reaper-workspace/notes/evaluation-protocol.md:872:  --batch results/paper-semantic/batch-claude-opus-5.json \
reaper-workspace/notes/evaluation-protocol.md:873:  --batch results/paper-semantic/batch-claude-sonnet-5.json \
reaper-workspace/notes/evaluation-protocol.md:874:  --batch results/paper-semantic/batch-codex-sol.json \
reaper-workspace/notes/evaluation-protocol.md:875:  --batch results/paper-semantic/batch-codex-terra.json \
reaper-workspace/notes/evaluation-protocol.md:877:  --output results/paper-semantic/simple-milestone.json
reaper-workspace/notes/evaluation-protocol.md:908:docker tag tla-agent-bench:local tla-agent-bench:semantic-current
reaper-workspace/notes/evaluation-protocol.md:917:commit), and the host CPU and memory profile.
reaper-workspace/notes/evaluation-protocol.md:1064:    --require semantic_validation=satisfied \
reaper-workspace/notes/evaluation-protocol.md:1067:    --evaluator semantic \
reaper-workspace/notes/evaluation-protocol.md:1068:    --results "results/paper-semantic/$2" \
reaper-workspace/notes/evaluation-protocol.md:1070:    --output "results/paper-semantic/plan-$2.json"
reaper-workspace/notes/evaluation-protocol.md:1084:    --require semantic_validation=satisfied \
reaper-workspace/notes/evaluation-protocol.md:1087:    --evaluator semantic \
reaper-workspace/notes/evaluation-protocol.md:1088:    --results "results/paper-semantic/$2" \
reaper-workspace/notes/evaluation-protocol.md:1093:    --semantic-image tla-agent-bench:semantic-current \
reaper-workspace/notes/evaluation-protocol.md:1095:    --semantic-timeout-seconds 600 \
reaper-workspace/notes/evaluation-protocol.md:1096:    --output "results/paper-semantic/batch-$2.json"
reaper-workspace/notes/evaluation-protocol.md:1105:`--diagnostic-timeout-seconds` and `--semantic-timeout-seconds` must be
reaper-workspace/notes/evaluation-protocol.md:1165:- Scoring containers. `score_in_docker` hard-codes `--cpus 8 --memory 16g`
reaper-workspace/notes/evaluation-protocol.md:1171:- The semantic sidecar. `run_semantic_sidecar` takes
reaper-workspace/notes/evaluation-protocol.md:1206:`tla-agent-bench:local` and `tla-agent-bench:semantic-current` both point at
reaper-workspace/notes/evaluation-protocol.md:1209:`*-breadth-*` subcommands and has no `evaluate-task-semantics`. Wave B fails
reaper-workspace/notes/evaluation-protocol.md:1323:Wave B number as a benchmark score.
reaper-workspace/notes/evaluation-protocol.md:1330:the host CPU model, core count, memory, and Docker resource allocation
reaper-workspace/notes/evaluation-protocol.md:1387:**Blocker 2 — `evaluate-task-semantics` crashes. This breaks Wave B.**
reaper-workspace/notes/evaluation-protocol.md:1393:$ uv run tlabench evaluate-task-semantics dataset/tasks/transaction-commit/task.yaml \
reaper-workspace/notes/evaluation-protocol.md:1401:Impact: `run_semantic_sidecar` invokes this subcommand inside the container
reaper-workspace/notes/evaluation-protocol.md:1404:`RuntimeError("semantic sidecar returned invalid JSON ...")`
reaper-workspace/notes/evaluation-protocol.md:1406:`orchestration_error` and the batch exits 2. **The entire 240-run semantic
reaper-workspace/notes/evaluation-protocol.md:1419:[ ] Fresh image verified to expose evaluate-task-semantics
reaper-workspace/notes/evaluation-protocol.md:1427:[ ] Host CPU, memory, and Docker resource limits recorded
reaper-workspace/papers/2307.13854-notes.md:17:loop. This placement shows that the benchmark accepts different valid action
docs/DATASET.md:19:- [1. Artifact-first strategy](#1-artifact-first-strategy)
docs/DATASET.md:30:TLA+/PlusCal specification authored and maintained outside this benchmark.
docs/DATASET.md:32:The benchmark may add only:
docs/DATASET.md:55:project's time-tested design artifact, not one benchmark curator's
docs/DATASET.md:78:contamination fingerprint, but contributes no new lineages.
docs/DATASET.md:85:but no new semantic roots. SysMoBench contributes implementation traces and
docs/DATASET.md:86:conformance machinery, but its public prompts are too contaminated for direct
docs/DATASET.md:105:   semantic roots. Helper, model-check, and refinement modules do not qualify.
docs/DATASET.md:107:   budget. Generate the benchmark namespace and the opaque observable aliases
docs/DATASET.md:150:- a historical semantic commit;
docs/DATASET.md:156:Benchmark authors will no longer invent semantic variants.
docs/DATASET.md:160:Public golden specs are unavoidable under an artifact-first policy. Private tasks
docs/DATASET.md:206:| `semantic_validation` | The semantic contract passed exact bidirectional source identity. | `analysis/semantic-validation/contract.yaml`, `analysis/semantic-validation/config.cfg`, `analysis/semantic-validation/identity.yaml` |
docs/DATASET.md:222:  semantic_validation: unknown
docs/DATASET.md:242:  --require semantic_validation=satisfied \
docs/DATASET.md:253:support a benchmark task. A repository is not ready just because it contains
docs/DATASET.md:254:a `.tla` file; a benchmark task needs enough upstream records to run,
docs/DATASET.md:257:The rules protect three parts of the benchmark:
docs/DATASET.md:277:benchmark must ship or privately store the golden spec, configuration, dependency
docs/DATASET.md:298:**Reason:** Missing or changing dependencies can change semantics and make the
docs/DATASET.md:363:synchronization, shared-memory interleavings, recovery, scheduling, or another
docs/DATASET.md:368:benchmark score hard to interpret.
docs/DATASET.md:370:**Records:** Domain, category, participants, communication or memory model,
docs/DATASET.md:373:#### 10. Independent semantic lineage
docs/DATASET.md:377:protocol semantics change in a useful and documented way.
docs/DATASET.md:397:#### 12. No benchmark-authored protocol repair
docs/DATASET.md:404:repair creates a new golden spec owned by the benchmark team.
docs/DATASET.md:409:the model families evaluated by this benchmark. Reject a source when its TLA+
docs/DATASET.md:435:- `unsupported_tool_semantics`
docs/DATASET.md:448:properties. Never weaken a source check or create missing protocol semantics
docs/DATASET.md:453:Every benchmark candidate lives at `dataset/tasks/<task_id>/` and is described
docs/DATASET.md:481:    semantic-validation/        # backs the semantic_validation property
docs/DATASET.md:499:semantic discriminators, its scope, and its source record. It also contains a
docs/DATASET.md:559:Describe plausible near-miss semantics.
docs/DATASET.md:629:  semantic_validation: unknown
docs/DATASET.md:671:normalizes, or rewrites protocol semantics. It then runs the bounded execution
docs/DATASET.md:744:   near-miss semantics, finite scope, and abstraction assumptions. Record the
docs/DATASET.md:795:candidate-level check. When weak rather than strong fairness is semantically
docs/DATASET.md:858:necessary because a low lexical match does not prove semantic decontamination.
reaper-workspace/papers/2310.06770-notes.md:32:The repository-to-task path maps directly to the artifact-first import. The

exec
/bin/zsh -lc "sed -n '140,180p' docs/DATASET.md; sed -n '460,610p' reaper-workspace/notes/corpus-statistics.md; sed -n '250,375p' reaper-workspace/notes/evaluator-generation-scope.md; sed -n '460,510p' reaper-workspace/notes/evaluator-generation-scope.md" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 0ms:
comes after the pipeline.

### Task identity and variants

A distinct lineage requires a different upstream operational algorithm.
Multiple files, configurations, or refinements of one algorithm do not create
new lineages.

A non-lineage variant is allowed only when it already exists upstream as:

- a historical semantic commit;
- a documented protocol version or KIP/RFC;
- a correct/buggy pair retained by the project;
- a refinement level with a materially different transition boundary;
- an upstream fault, delivery, fairness, or consistency-mode model.

Benchmark authors will no longer invent semantic variants.

### Contamination control

Public golden specs are unavoidable under an artifact-first policy. Private tasks
therefore use:

- obscure and industrial sources in addition to canonical examples;
- opaque task IDs and mechanically generated observable aliases;
- prompts derived independently from prose rather than TLA comments;
- no protocol title, repository, authors, DOI, module names, or distinctive
  identifiers in agent-visible material;
- offline evaluation and hidden source/path metadata;
- lexical matching against public specs and papers;
- hidden properties, traces, configs, and upstream bug/fix distinctions.

Canonical teaching corpora are reserved primarily for public development and
anchor tasks.

### Capacity conclusion

The verified named sources provide roughly 100 defensible roots before the
GitHub long tail is fully audited. Unverified ledger slots remain explicit
gaps. Property filters can select a fixed allocation when an experiment needs
one. Agent scores do not replace tasks or change source admission. Models
`transaction-commit`. State this limit clearly in the paper.

### 4.5 Property state by source class

| Class | Tasks | `bounded_execution` sat. | `task_definition` sat. | `semantic_validation` sat. | `evaluator_validation` sat. |
|---|---|---|---|---|---|
| A canonical TLA+ | 90 | 43 | 34 | 5 | 6 |
| B organization | 61 | 23 | 23 | 6 | 0 |
| C academic lab | 5 | 3 | 3 | 0 | 0 |
| D individual | 51 | 14 | 21 | 9 | 0 |

All 6 evaluator-complete tasks come from the canonical class. This is a
contamination risk for the current scorable set. Section 5 explains.

## 5. Contamination surface

Public golden specs are unavoidable under the artifact-first policy of
`docs/DATASET.md` section 1. The controls are listed under "Contamination
control" in that document. This section measures the exposure.

### 5.1 Four-way classification by repository URL

The rule uses only the repository owner in the URL. Class A is the `tlaplus`
GitHub organization plus `lamport.org`. Class B is a company, foundation, or
product organization account. Class C is a university lab or a paper artifact
account. Class D is a personal account.

| Class | Repos | Tasks | Share | Contamination risk |
|---|---|---|---|---|
| A: canonical public TLA+ corpus | 3 | 90 | 43.5% | High. Widely mirrored and indexed. |
| B: organization-owned production repository | 22 | 61 | 29.5% | Medium. Public but less mirrored. |
| C: academic lab or paper artifact | 4 | 5 | 2.4% | Low to medium. |
| D: individual or small-community repository | 23 | 51 | 24.6% | Low. Long tail. |
| **Total** | **52** | **207** | **100%** | |

Obscure and industrial sources (classes B, C, and D together) supply
**117 tasks (56.5%)**. `tlaplus/Examples` alone supplies 83 tasks (40.1%).

By domain: class A is 51 distributed and 39 concurrent; class B is 46
distributed and 15 concurrent; class C is 2 distributed and 3 concurrent;
class D is 27 distributed and 24 concurrent.

### 5.2 Class A: canonical public TLA+ corpus (3 repositories, 90 tasks)

| Tasks | Repository |
|---|---|
| 83 | https://github.com/tlaplus/Examples |
| 6 | https://lamport.org/tla/wildfire-challenge.zip |
| 1 | https://github.com/tlaplus/azure-cosmos-tla |

`docs/DATASET.md` records that FormaLLM extracts 205 modules from TLA+
Examples, that FM-Alpaca and FM-Bench derive TLA slices mainly from TLA+
Examples, and that `phanerozoic/TLA-Plus` indexes 408 Examples files. Treat
these as a contamination fingerprint for the 83 Examples-derived tasks. The
same document reserves canonical teaching corpora "primarily for public
development and anchor tasks".

The 6 wildfire tasks are also the 6 tasks without a license record, so they
cannot be published in their current state.

### 5.3 Class B: organization-owned repositories (22 repositories, 61 tasks)

| Tasks | Repository |
|---|---|
| 10 | https://github.com/dfinity/formal-models |
| 6 | https://github.com/cometbft/cometbft |
| 5 | https://github.com/Azure/unbounded |
| 5 | https://github.com/aneoconsulting/ArmoniK.Spec |
| 5 | https://github.com/microsoft/CCF |
| 5 | https://github.com/pingcap/tla-plus |
| 3 | https://github.com/apache/zookeeper |
| 3 | https://github.com/iotaledger/wasp-legacy |
| 2 | https://github.com/cartesi/sequencer |
| 2 | https://github.com/deepcausa/safeatomic |
| 2 | https://github.com/obsidiandynamics/spire-tla |
| 2 | https://github.com/scalecube/scalecube-prism |
| 2 | https://github.com/ubisoft/task-scheduler |
| 1 | https://github.com/Entrolution/bengal-stm |
| 1 | https://github.com/JuliaLang/julia |
| 1 | https://github.com/aio-libs/aiorwlock |
| 1 | https://github.com/cactusdynamics/cactus-rt |
| 1 | https://github.com/etcd-io/raft |
| 1 | https://github.com/linkedin/venice |
| 1 | https://github.com/mongodb/mongo |
| 1 | https://github.com/tursodatabase/turso |
| 1 | https://github.com/unodb-dev/unodb |

### 5.4 Class C: academic lab or paper artifact (4 repositories, 5 tasks)

| Tasks | Repository |
|---|---|
| 2 | https://github.com/plasma-umass/scalene |
| 1 | https://github.com/LeaveSHY/Evolv-BFT-Artifact |
| 1 | https://github.com/cwi-swat/tla-ci |
| 1 | https://github.com/rs3lab/kernel-tla |

### 5.5 Class D: individual or small-community repositories (23 repositories, 51 tasks)

| Tasks | Repository |
|---|---|
| 9 | https://github.com/Vanlightly/raft-tlaplus |
| 7 | https://github.com/northriv/KAME |
| 4 | https://github.com/Alexander-N/tla-specs |
| 4 | https://github.com/Vanlightly/kafka-tlaplus |
| 4 | https://github.com/lemmy/BlockingQueue |
| 3 | https://github.com/Vanlightly/vsr-tlaplus |
| 2 | https://github.com/Gerold103/serverbox |
| 2 | https://github.com/lorin/tla-prophecy |
| 2 | https://github.com/pduarte21/tla-plus-by-example |
| 1 | https://github.com/JoshuaRowePhantom/Phantom.Coroutines |
| 1 | https://github.com/Tuntii/KayaDB |
| 1 | https://github.com/Vanlightly/bookkeeper-tlaplus |
| 1 | https://github.com/danwt/demo-chain-replication |
| 1 | https://github.com/danwt/demo-primary-backup-replication |
| 1 | https://github.com/dgpv/SASwap_TLAplus_spec |
| 1 | https://github.com/dredozubov/hazmat |
| 1 | https://github.com/lorin/snapshot-isolation-tla |
| 1 | https://github.com/nikolskiy/learn-tla |
| 1 | https://github.com/oxarbitrage/zcash-p2p-spec |
| 1 | https://github.com/peterzeller/TLA-broadcast-algorithms |
| 1 | https://github.com/polikow/bully_election |
| 1 | https://github.com/stephanfr/minimalstdlib |
| 1 | https://github.com/wallstop/fortress-rollback |

Two notes for the paper. First, the `Vanlightly/*` repositories (17 tasks) sit
on a personal account but track industrial protocols. Second, class D covers
several personal accounts that hold company or research software, so the class
boundary between B and D is an editorial choice. The repository list above
lets a reader re-derive any other grouping.

### 5.6 Contamination risk of the scorable set

All 6 tasks with `evaluator_validation: satisfied` come from class A. Any
headline score computed today therefore measures the most contaminated part of
the corpus. Do not report a headline score without this caveat, and prioritize
class B and class D tasks for the next evaluator packages.

## 6. Comparison anchors from the literature notes

Evidence: `reaper-workspace/notes/literature.md` and the seven note files in
`reaper-workspace/papers/`. The PDF cache at `.context/literature-papers/` is
not present in this checkout.

**Gap warning.** The committed literature notes record venue, contribution, and
evaluation model. They do **not** record a task count for any of the 10
benchmarks. The only numbers in `reaper-workspace/papers/*.md` are publication
years. The task-count column below is therefore blank. Fill it from the PDFs
before the paper cites a number. Do not infer a count from memory.

### 6.1 Same-goal benchmarks (10)

uses a `lassos:` key plus a `source_scope_note:` key and would **fail**
`FairnessLassoCorpus` if it were ever loaded; it is tolerated only because that
task has `has_liveness: false`, so `validation.py:117` never reads it. And
three packages hold more `mutants/*.tla` files than `mutants.yaml` records
(16/14, 16/14, 14/12) — nothing cross-checks the directory against the corpus.

---

## 4. Per-artifact generability

Inputs assumed available: the frozen golden `Solution.tla`, the task manifest
`task.yaml` with its observable interface, and the three public task
configurations.

| Artifact | Mechanical? | What it needs from a curator |
|---|---|---|
| **3 finite configs** (`success-{small,medium,edge}.cfg`) | **Partly.** The constant assignments already exist in the public `task.yaml` `configurations[]`. The template is 5–6 lines. | The `INVARIANT` and `PROPERTY` names, which are hidden operators that do not exist until `Check.tla` is written. So: mechanical **after** `Check.tla`, not before. |
| **>=20 positive traces** | **Yes, in principle.** `extract_projected_trace_basis.py` plus `select_action_covering_projected_traces.py` produce exactly this from an exhausted graph, with guaranteed per-action coverage. | Two blockers. (i) The pipeline needs `analysis/semantic-validation/contract.yaml`, which describes the *upstream* module, not the golden `Solution.tla`; a golden-spec variant of `wrapper_text()` is needed. (ii) `project_graph` and `enumerate_positive_traces` were **deleted** (section 5). Also the projected state strings must be rewritten into TLA+ expressions — general for `cactus`-shaped values, task-specific for function- or record-valued variables (section 2.3a). |
| **>=20 negative traces** | **Yes.** `derive_negative_projected_traces.py` is 146 lines of pure graph work and asserts that every action is distinguished. | Nothing, given a full-state exhausted projection. |
| **>=12 retained mutants** | **Partly.** The token-mutation engine in `generate_source_mutant_suite.py` is general, and non-equivalence is machine-checked against the exact graph. | Three gaps. (i) It requires a PlusCal `BEGIN TRANSLATION` region; a hand-written golden `Solution.tla` has none. (ii) `MutantRecord` requires `kind` from a 12-member `MutationKind` enum, `description`, `changed_assumption`, and `distinguishing_witness` — a token flip cannot supply a semantic kind or an English rationale. (iii) DATASET.md:794 requires a retained **omitted-fairness** mutant, which no token rule produces. The six shipped packages use semantically named mutants (`omit-rm-prepare`, `manager-redecides`, `pass-ignores-black`), each authored as an anchored text substitution with a `count(old) == 1` guard. |
| **Hidden safety checks** (`Check.tla`) | **No.** | Entirely human. `ring-credit-termination/evaluator/Check.tla` defines `HiddenCounterSum`, `HiddenPendingSum`, `HiddenTerminated`, `HiddenDetected`, `HiddenSafety`, `HiddenLiveness`, `HiddenSystem`, `HiddenRequiredFairness`, plus four reachability predicates and three alternative fairness specs — 60 lines of protocol semantics. A generator can emit the module skeleton and the `EXTENDS Solution` line, nothing more. |
| **Fairness lassos** | **No.** | Each case names a `fairness_variant` ("candidate Spec", "only StartRound fair", …) and an `expected_liveness` boolean. The variants are hidden `Spec` formulas in `Check.tla`. Purely curator work. The `.cfg` files that drive them are then mechanical. |
| **`Check.tla`** | **No.** | See above. |
| **`checks.yaml`** | **Partly.** Ids, timeouts, `max_states`, and the module/config wiring are boilerplate. `positive_trace_count`, `negative_trace_count`, `minimum_mutants`, `fairness_lasso_count`, and `expected_action_coverage` are all derivable by counting the other artifacts and reading the interface. | The gate assignment per check and the one-line `description`. Nine gates must be covered (`validation.py:186–193`); a generator cannot decide which hidden config satisfies `under_specification` versus `over_specification`. |
| **`audit.yaml`** | **Yes.** Merging the outputs of `audit_trace_corpus` and `record_mutant_audit` under `traces:` and `mutants:` keys is a 10-line function that does not exist yet. | Nothing. |
| **`golden/Solution.tla`** | **No.** Prerequisite, not output. |

Rough split: the trace half is 60–70 percent mechanical; the mutant half is
about 30 percent mechanical; the hidden-check half is 0 percent mechanical.
And the hidden checks gate the configs, which gate `checks.yaml`.

---

## 5. Cost of one new evaluator package

### 5.1 Hard prerequisite: no candidate has a golden spec

Only 6 tasks have a frozen golden submission
(`ls examples/submissions` → the same six that already have complete
packages). Exactly one task in the repo has an `evaluator/golden/Solution.tla`
without any other evaluator record: `dataset/tasks/aiorwlock-current-production/`.

**None of the 20 `semantic_validation: satisfied` candidates has a golden
spec.** Authoring and freezing it — from the prompt, without reading the
upstream module, to preserve the blind-rebuild property — is therefore step 0
for every one of them, and it is entirely human or agent work.

### 5.2 Deleted library code that must return

`git show 9495fcc3^:src/tla_agent_bench/projected_trace_basis.py` still has
`projected_id` (line 106), `project_graph` (111), and
`enumerate_positive_traces` (148). The relocation in commit `9495fcc3` carried
only `RawEdge`, `RawGraph`, `parse_state_label`, and `parse_dot_graph` into
`src/tla_agent_bench/tla/trace_basis.py:66`. The two projection functions
exist nowhere in `src/`, `tests/`, `scripts/`. Any general trace generator must
restore roughly 80 lines from `9495fcc3^`.

`task_eval.py` moved to `src/tla_agent_bench/tla/probe.py` (`pinned_toolchain`
at line 662). `src/tla_agent_bench/host_lock.py:15`
(`exclusive_host_probe_lock`) is unchanged.

### 5.3 TLC budget

For a task the size of `kame-separate-counts-orphan-chain` (1 944 distinct
states):

| Step | TLC runs | Notes |
|---|---|---|
| Exhaust the golden graph and dump DOT | 1 | The only expensive run. Cost scales with the task state space. |
| Select positive traces | 0 | Pure graph work. |
| Derive negative traces | 0 | Pure graph work. |
| Screen mutants for non-equivalence | 1 per candidate mutation | The deleted engine enumerated dozens and kept the first 12 that differed. Budget 30–60 short runs. |
| `audit-evaluator-api` | 0 (SANY only) | Already general. |
| `audit-traces` | **1 per witness = 40+** | `curation.py:169`, serial by default. |
| Run each retained mutant through the scorer | **1 scoring run per mutant = 12+**, each of which runs every check in `checks.yaml` (13–26 checks) | The dominant cost. `record_mutant_audit` only ingests the results. |
| Golden run through all gates (release gate) | 1 scoring run | |

Total: roughly **90–130 TLC invocations**, of which about 40 are the trace
replay and the rest are mutant screening plus mutant scoring. On the six
existing tasks each individual run is seconds. On a candidate like
`turso-sqlite-wal-transactions` (1.75 M distinct, 16.5 M generated) the
graph-exhaustion run alone would dominate everything.

### 5.4 Curator decisions per package

1. Author and freeze `golden/Solution.tla`.
2. Author `Check.tla`: the hidden safety invariant, the hidden liveness
   property, `HiddenRequiredFairness` over the candidate's exposed actions, and
   one reachability predicate per positive property.
3. Choose the three finite scopes and name the invariant and property for each.
4. Assign each check to one of the nine mandatory gates and write its
   description.
5. Author 12+ semantic mutants: pick the guard or update to break, choose the
   `MutationKind`, write the `changed_assumption`, and bind each to a
   distinguishing witness id.
6. Author 4+ fairness cases and their `fairness_variant` names.
7. Write English descriptions for 40 witnesses (`TraceWitness.description` is
   `min_length=1` and required).

Item 7 is the one place where a generator can help most cheaply: the
description could be templated from the action and the trace kind, as
`build_cactus_trace_corpus.py` did.

Realistic estimate for a cheap task: **1 day of curator work plus 1–2 hours of
TLC**, of which a general command could remove perhaps 3–4 hours of the curator
work (traces, negatives, config boilerplate, `checks.yaml` counters,
`audit.yaml` merge) and none of the semantic work.

---

## 6. Proposed command

### 6.1 Name and signature

```
uv run tlacurator build-evaluator-records TASK
  --golden PATH            # directory holding the frozen Solution.tla (+ .cfg)
  --config KIND            # small | medium | edge; default small
  --positive N             # default 20
  --negative N             # default 20
  --max-states N           # default 10000; refuse above this
  --timeout-seconds N      # default 120
  --jar PATH               # as the other tlacurator audit subcommands
  --check                  # compare against the committed files, do not write
```

| the observable interface declares an action that the golden spec does not define | refuse |

### 6.6 What it explicitly cannot generate

The command must refuse to touch, and the docs must say a curator authors:

1. **`golden/Solution.tla`.** Prerequisite. Producing it from the upstream
   module would destroy the blind-rebuild property the dataset is built on.
2. **`Check.tla` and any hidden module.** Hidden safety invariants, hidden
   liveness properties, `HiddenRequiredFairness`, reachability predicates, and
   alternative fairness specs are protocol semantics. Nothing in the task
   manifest determines them. Inventing one would violate the CLAUDE.md rule
   against invented invariants.
3. **`evaluator/*.cfg`.** Each names hidden operators from item 2.
4. **`checks.yaml`.** The nine-gate assignment (`validation.py:186–193`) is a
   semantic judgement. The command may later emit the numeric counters
   (`positive_trace_count`, `negative_trace_count`, `expected_action_coverage`)
   into an existing file, but must not create the file.
5. **`mutants.yaml` and `mutants/`.** `MutationKind`, `changed_assumption`, and
   `distinguishing_witness` are semantic. The token-mutation engine could
   return later as a separate `propose-mutants` command that emits
   *candidates* for a curator to name and accept — but only after the golden
   specs exist, and it needs a PlusCal translation region that hand-written
   golden specs do not have.
6. **`fairness-lassos.yaml`.** Each case names a hidden fairness variant.
7. **Any English `description`.** Both `TraceWitness.description` and
   `MutantRecord.description` are `min_length=1`. The command should emit a
   deterministic templated description ("shortest reachable witness for action
   X") and record in the docs that a curator may replace it; it must not claim
   the description is a semantic rationale.

---

## 7. Candidate ranking

Source: `dataset/metadata.yaml` — 20 tasks have
`properties.semantic_validation.state: satisfied`. The six with a complete
evaluator package all carry `semantic_validation: unknown` plus
`evaluator_validation: satisfied`, so the two sets are **disjoint**. All 20
semantic-satisfied tasks are candidates and **none has any `evaluator/`
directory**.

Signals actually available (three planned ones are not):
`analysis/bounded-execution.yaml` has **no depth field and no exhaustion
field** — depth is only recoverable by regex over the truncated
`tlc[].stdout_tail`. `finite-evaluation-dossier.yaml` **does not exist anywhere
in the repo**, so the `mechanical_exact_source_promotion_v1` marker cannot
discriminate. `config_model_value_substitutions` is not a contract key; the
real ones are `config_model_values` and `config_scope_substitutions`.
`metadata has_liveness` is `false` for all 20 and is **unreliable** — 12 of
them declare `WF_`/`SF_` or a `PROPERTY` line in their upstream `.cfg`.

2026-07-25T14:55:06.192036Z ERROR codex_models_manager::manager: failed to renew cache TTL: missing field `supports_reasoning_summaries` at line 88 column 5
codex
One repository-level issue changes the compute decision: the proposed “one general command” can recover trace and boilerplate generation, but it cannot generate the golden submission, hidden safety/liveness checks, semantic mutants, or fairness cases. The repository’s own scope analysis estimates about one curator-day per cheap task, and the 20 semantically validated tasks have no golden submissions. I’ll include this as a pre-compute blocker, not treat the command as automatic evaluator growth.
exec
/bin/zsh -lc "nl -ba docs/HARNESS.md | sed -n '150,240p'; nl -ba reaper-workspace/notes/evaluator-generation-scope.md | sed -n '286,365p'; nl -ba reaper-workspace/notes/evaluator-generation-scope.md | sed -n '488,505p'" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 0ms:
   150	  --agent claude --model claude-fable-5 --effort high --run-seed 1
   151	```
   152	
   153	An executor holds one agent CLI, one model, and one reasoning effort. The
   154	`--agent` option selects the executor. The `--model` and `--effort` options
   155	override the defaults of that executor. The runner records all three values in
   156	`run.json`. Omit `--effort` to use the default for the agent: `max` for Codex
   157	and `high` for Claude.
   158	
   159	The runner provides only the public task, quick reference, and pinned TLA+
   160	Tools. It creates an anonymous workspace outside the repository and places the
   161	model process under the recorded `seatbelt-repository-deny-v1` profile, which
   162	denies every repository read and write. The workspace is copied into the result
   163	record only after the model exits. SANY and TLC calls are brokered
   164	into a separate container with `--network none`, 8 CPUs, 16 GB RAM, and no
   165	capabilities.
   166	
   167	The benchmark does not gate a run on host capacity. The container CPU and
   168	memory settings are a declared runtime profile, not a scored limit and not an
   169	eligibility criterion. The harness limits only agent behavior: wall-clock time,
   170	tokens, and tool events. Give the Docker daemon enough capacity for the
   171	declared profile before you start a batch.
   172	
   173	Post-generation scoring forwards the same declared CPU limit as the TLC
   174	worker count inside the evaluator container; it does not silently revert
   175	official agent submissions to the scorer's one-worker library default. The
   176	wall-clock and tool-event limits are supervised live. The 250,000-token limit
   177	is an official accounting limit, not hard token isolation: Claude usage is
   178	observable and enforceable only between model invocations, while Codex
   179	reports authoritative usage only in the terminal `turn.completed` event. A
   180	Codex run can therefore exceed the limit before the runner can observe it.
   181	Each `run.json` records `token_enforcement` as `per_invocation` or
   182	`post_hoc`; older records default to `unrecorded`.
   183	
   184	An official run must have all of the following:
   185	
   186	- exact requested model, reasoning effort, and CLI version recorded;
   187	- exact filesystem sandbox profile recorded;
   188	- successful CLI terminal event and exit code zero;
   189	- final usage record present;
   190	- all three budgets satisfied;
   191	- valid declared submission package;
   192	- separate evaluator result.
   193	
   194	Provider capacity failures and missing provider responses are ineligible and
   195	must be rerun with the same model and run-seed slot. Budget terminations,
   196	malformed packages, and semantic failures are eligible failed attempts and
   197	remain in the denominator. No failure is silently replaced by a fallback
   198	model.
   199	
   200	Use `tlabench summarize-agent-runs RESULTS` to audit eligibility. A task
   201	enters the official mean pass@1 only after three distinct eligible run seeds
   202	exist. Store run records under `results/`. Every batch result records the
   203	dataset metadata hash and the exact property filter from its plan. Only
   204	semantically eligible runs enter the denominator. An agent score cannot change
   205	the selected task set.
   206	
   207	## 2. Evaluator security
   208	
   209	Generation and scoring are separate trust domains. The agent sees only the
   210	prompt, public task data, local documentation, and toolchain. Private modules
   211	are mounted only after generation has ended.
   212	
   213	On the supported macOS baseline host, generation occurs in a randomly named
   214	temporary workspace outside the repository. The model CLI is a child of
   215	`sandbox-exec` using `seatbelt-repository-deny-v1`, which denies all repository
   216	reads and writes even when the model invokes an absolute shell path. A baseline
   217	run without this recorded profile is ineligible. Other operating systems must
   218	provide an equivalent external filesystem sandbox; the runner refuses to label
   219	an unsandboxed run official.
   220	
   221	Untrusted scoring uses the container profile in `docker/compose.yaml`: no
   222	network, read-only root filesystem, all Linux capabilities dropped, no new
   223	privileges, 256-process limit, 8 CPUs, 16 GB RAM, and an isolated temporary
   224	filesystem. Production deployment must additionally enforce a 90-minute wall
   225	clock limit, 20,000,000 model-token safety ceiling, and 300 agent tool calls
   226	outside the container.
   227	
   228	The harness does not attest host capacity and does not make an official score
   229	depend on it. Host CPU and memory depend on the local toolchain, so they are an
   230	operator concern, not a benchmark property. The declared container profile
   231	above remains the reference environment for comparable TLC stage timings.
   232	Report the host profile with a result set when timings matter.
   233	
   234	The 90-minute limit applies to agent generation, not to the trusted
   235	post-generation scorer. The scorer runs many TLC stages sequentially, each
   236	with its task-declared timeout. Its outer Docker deadline is derived from the
   237	sum of those check, trace-replay, and possible refinement limits plus bounded
   238	startup and cleanup margin; it therefore cannot preempt a healthy inner stage.
   239	If that aggregate backstop is reached, the wrapper force-removes the named
   240	Docker container. Killing only the Docker CLI is insufficient because the
   286	
   287	Only 6 tasks have a frozen golden submission
   288	(`ls examples/submissions` → the same six that already have complete
   289	packages). Exactly one task in the repo has an `evaluator/golden/Solution.tla`
   290	without any other evaluator record: `dataset/tasks/aiorwlock-current-production/`.
   291	
   292	**None of the 20 `semantic_validation: satisfied` candidates has a golden
   293	spec.** Authoring and freezing it — from the prompt, without reading the
   294	upstream module, to preserve the blind-rebuild property — is therefore step 0
   295	for every one of them, and it is entirely human or agent work.
   296	
   297	### 5.2 Deleted library code that must return
   298	
   299	`git show 9495fcc3^:src/tla_agent_bench/projected_trace_basis.py` still has
   300	`projected_id` (line 106), `project_graph` (111), and
   301	`enumerate_positive_traces` (148). The relocation in commit `9495fcc3` carried
   302	only `RawEdge`, `RawGraph`, `parse_state_label`, and `parse_dot_graph` into
   303	`src/tla_agent_bench/tla/trace_basis.py:66`. The two projection functions
   304	exist nowhere in `src/`, `tests/`, `scripts/`. Any general trace generator must
   305	restore roughly 80 lines from `9495fcc3^`.
   306	
   307	`task_eval.py` moved to `src/tla_agent_bench/tla/probe.py` (`pinned_toolchain`
   308	at line 662). `src/tla_agent_bench/host_lock.py:15`
   309	(`exclusive_host_probe_lock`) is unchanged.
   310	
   311	### 5.3 TLC budget
   312	
   313	For a task the size of `kame-separate-counts-orphan-chain` (1 944 distinct
   314	states):
   315	
   316	| Step | TLC runs | Notes |
   317	|---|---|---|
   318	| Exhaust the golden graph and dump DOT | 1 | The only expensive run. Cost scales with the task state space. |
   319	| Select positive traces | 0 | Pure graph work. |
   320	| Derive negative traces | 0 | Pure graph work. |
   321	| Screen mutants for non-equivalence | 1 per candidate mutation | The deleted engine enumerated dozens and kept the first 12 that differed. Budget 30–60 short runs. |
   322	| `audit-evaluator-api` | 0 (SANY only) | Already general. |
   323	| `audit-traces` | **1 per witness = 40+** | `curation.py:169`, serial by default. |
   324	| Run each retained mutant through the scorer | **1 scoring run per mutant = 12+**, each of which runs every check in `checks.yaml` (13–26 checks) | The dominant cost. `record_mutant_audit` only ingests the results. |
   325	| Golden run through all gates (release gate) | 1 scoring run | |
   326	
   327	Total: roughly **90–130 TLC invocations**, of which about 40 are the trace
   328	replay and the rest are mutant screening plus mutant scoring. On the six
   329	existing tasks each individual run is seconds. On a candidate like
   330	`turso-sqlite-wal-transactions` (1.75 M distinct, 16.5 M generated) the
   331	graph-exhaustion run alone would dominate everything.
   332	
   333	### 5.4 Curator decisions per package
   334	
   335	1. Author and freeze `golden/Solution.tla`.
   336	2. Author `Check.tla`: the hidden safety invariant, the hidden liveness
   337	   property, `HiddenRequiredFairness` over the candidate's exposed actions, and
   338	   one reachability predicate per positive property.
   339	3. Choose the three finite scopes and name the invariant and property for each.
   340	4. Assign each check to one of the nine mandatory gates and write its
   341	   description.
   342	5. Author 12+ semantic mutants: pick the guard or update to break, choose the
   343	   `MutationKind`, write the `changed_assumption`, and bind each to a
   344	   distinguishing witness id.
   345	6. Author 4+ fairness cases and their `fairness_variant` names.
   346	7. Write English descriptions for 40 witnesses (`TraceWitness.description` is
   347	   `min_length=1` and required).
   348	
   349	Item 7 is the one place where a generator can help most cheaply: the
   350	description could be templated from the action and the trace kind, as
   351	`build_cactus_trace_corpus.py` did.
   352	
   353	Realistic estimate for a cheap task: **1 day of curator work plus 1–2 hours of
   354	TLC**, of which a general command could remove perhaps 3–4 hours of the curator
   355	work (traces, negatives, config boilerplate, `checks.yaml` counters,
   356	`audit.yaml` merge) and none of the semantic work.
   357	
   358	---
   359	
   360	## 6. Proposed command
   361	
   362	### 6.1 Name and signature
   363	
   364	```
   365	uv run tlacurator build-evaluator-records TASK
   488	   X") and record in the docs that a curator may replace it; it must not claim
   489	   the description is a semantic rationale.
   490	
   491	---
   492	
   493	## 7. Candidate ranking
   494	
   495	Source: `dataset/metadata.yaml` — 20 tasks have
   496	`properties.semantic_validation.state: satisfied`. The six with a complete
   497	evaluator package all carry `semantic_validation: unknown` plus
   498	`evaluator_validation: satisfied`, so the two sets are **disjoint**. All 20
   499	semantic-satisfied tasks are candidates and **none has any `evaluator/`
   500	directory**.
   501	
   502	Signals actually available (three planned ones are not):
   503	`analysis/bounded-execution.yaml` has **no depth field and no exhaustion
   504	field** — depth is only recoverable by regex over the truncated
   505	`tlc[].stdout_tail`. `finite-evaluation-dossier.yaml` **does not exist anywhere

2026-07-25T14:56:13.730222Z ERROR codex_models_manager::manager: failed to renew cache TTL: missing field `supports_reasoning_summaries` at line 88 column 5
codex
1. **No, not as a convincing ACL main-track benchmark evaluation.** Six tasks provide six independent semantic lineages; the three seeds estimate run variance, not task generalization. Tier 2 does not compensate because build, execution, and interface success can reward semantically wrong specifications.

My minimum is **30 Tier-1 tasks**, with at least **20 from non-canonical sources**, representation from both concurrency domains, and no source supplying more than approximately 20%. Thirty is still small, but one task then changes the aggregate by 3.3% instead of 16.7%, paired model comparisons become meaningful, and source-stratified analysis becomes possible. I would prefer 50. With six, present the work as evaluator methodology plus a pilot, not as a benchmark comparison.

2. **Ranking: (d) > (a) > (b) > (c) > (e).**

A real private split is strongest, but “private” must mean that the source prose and golden transition system were unavailable to model developers before the relevant training cutoff. Hiding the evaluator for an already-public golden spec is not a private split. This option may therefore be unavailable under the present artifact-first corpus.

The strongest control you can actually execute is **(a)**: freeze a test set composed primarily of obscure and industrial sources, and reserve canonical examples as public development anchors. Pre-register the split before running agents.

Use **(b)** as an exposure assay. Test exact completion, module continuation, identifier recovery, and repository recognition. A positive result demonstrates exposure; a negative result does not demonstrate absence of exposure.

Use **(c)** only as forensic evidence. High distinctive overlap is suspicious. Low overlap proves little because a model can reconstruct known semantics with different syntax, while ordinary TLA+ necessarily shares many n-grams.

Option **(e)** is not a control. With all six headline tasks contaminated, it is an admission that the headline result has an uncontrolled alternative explanation.

3. **Today, artifact-first construction is careful engineering, not yet a research contribution.** “We did not invent the answers” is necessary benchmark hygiene.

It becomes citeable if you turn it into a reproducible construction method and validate its consequences. Show that it:

- scales to materially more lineages than expert-authored construction;
- reduces semantic disagreements or evaluator defects;
- preserves exact source identity through machine-checkable records;
- supports independently written, behaviorally equivalent solutions;
- exposes failures that textual or curator-authored goldens miss.

The strongest evidence would compare artifact-first tasks with conventionally authored tasks using independent expert adjudication, measured curation cost, and evaluator false-accept and false-reject rates.

4. **It is a secondary methods contribution, with the schema details in the appendix.** The important idea is not “five fields.” It is the separation of distinct suitability claims, backed by hash-linked records, with `unknown` remaining fail-closed.

Make it paper-worthy by reporting empirical consequences: how many tasks a conventional single “ready” flag would incorrectly admit, how often records become stale, inter-auditor agreement, and whether another group can reproduce each state. Without that evidence, give it half a methods page and put the state machine and record formats in the appendix.

5. **Acceptance-making result:** on at least 30 Tier-1 tasks, including 20 non-canonical tasks, agents pass build/execution on **at least 70%** of runs but pass the complete semantic evaluator on only **10–40%**, with at least half of post-build failures attributable to refinement, negative traces, mutants, or fairness. That establishes a measurable gap between producing executable TLA+ and specifying the correct protocol. A **15-point or larger** paired difference between agents, with a lineage-resampled confidence interval excluding zero, would strengthen it but is not essential.

**Rejection-making result:** blinded experts submit independently written specifications that reviewers judge correct, but the evaluator rejects **10% or more**. That would show the oracle measures conformity to one representation or finite abstraction, not protocol correctness. No model result repairs that construct-validity failure.

6. **Yes, but only under strict conditions.** A zero headline can be informative if agents usually reach the semantic gates. It is not informative if they mostly fail packaging, SANY, or TLC termination.

To make zero publishable, show:

- blinded experts pass at least 90–95%;
- agents pass build/execution on at least 70%;
- failures concentrate in interpretable semantic gates;
- candidates distinguish some mutants and traces, producing a graded capability profile;
- prompt-sufficiency adjudication finds no missing operational requirements;
- controlled repair experiments show whether counterexamples let agents correct failures.

Report gate-survival curves, failure taxonomy, budget trajectories, and representative redacted errors. With only six tasks, 0/18 runs per agent still gives a very weak task-level conclusion. Do not market it as “models cannot write formal specifications.”

7. **You are not asking enough about construct validation and operational readiness.**

First: can two independent experts reconstruct acceptable but structurally different specifications from each prompt? This is the decisive prompt-sufficiency and oracle-flexibility test.

Second: what are the evaluator’s measured false-positive and false-negative rates on expert solutions and deliberately flawed solutions? Self-generated mutants can overfit the evaluator to its own mutation model.

Third: the proposed general command does not solve the main scaling problem. The repository says that it cannot generate golden submissions, hidden properties, semantic mutants, or fairness cases. It estimates roughly one curator-day per cheap task. The 20 candidates have no golden submissions ([scope analysis](/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/reaper-workspace/notes/evaluator-generation-scope.md:287)).

Fourth: the six evaluator-complete tasks have `semantic_validation: unknown`, while the 20 semantically validated tasks are disjoint from them ([candidate analysis](/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/reaper-workspace/notes/evaluator-generation-scope.md:493)). Resolve that before calling Tier 1 fully validated.

Finally, freeze the budget definition before spending money. The current harness policy calls **250,000 tokens** the official accounting limit, while **20 million** is a safety ceiling ([HARNESS.md](/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/docs/HARNESS.md:173)). Your planned 20-million-token official budget conflicts with the repository’s source of truth.
tokens used
54,457
1. **No, not as a convincing ACL main-track benchmark evaluation.** Six tasks provide six independent semantic lineages; the three seeds estimate run variance, not task generalization. Tier 2 does not compensate because build, execution, and interface success can reward semantically wrong specifications.

My minimum is **30 Tier-1 tasks**, with at least **20 from non-canonical sources**, representation from both concurrency domains, and no source supplying more than approximately 20%. Thirty is still small, but one task then changes the aggregate by 3.3% instead of 16.7%, paired model comparisons become meaningful, and source-stratified analysis becomes possible. I would prefer 50. With six, present the work as evaluator methodology plus a pilot, not as a benchmark comparison.

2. **Ranking: (d) > (a) > (b) > (c) > (e).**

A real private split is strongest, but “private” must mean that the source prose and golden transition system were unavailable to model developers before the relevant training cutoff. Hiding the evaluator for an already-public golden spec is not a private split. This option may therefore be unavailable under the present artifact-first corpus.

The strongest control you can actually execute is **(a)**: freeze a test set composed primarily of obscure and industrial sources, and reserve canonical examples as public development anchors. Pre-register the split before running agents.

Use **(b)** as an exposure assay. Test exact completion, module continuation, identifier recovery, and repository recognition. A positive result demonstrates exposure; a negative result does not demonstrate absence of exposure.

Use **(c)** only as forensic evidence. High distinctive overlap is suspicious. Low overlap proves little because a model can reconstruct known semantics with different syntax, while ordinary TLA+ necessarily shares many n-grams.

Option **(e)** is not a control. With all six headline tasks contaminated, it is an admission that the headline result has an uncontrolled alternative explanation.

3. **Today, artifact-first construction is careful engineering, not yet a research contribution.** “We did not invent the answers” is necessary benchmark hygiene.

It becomes citeable if you turn it into a reproducible construction method and validate its consequences. Show that it:

- scales to materially more lineages than expert-authored construction;
- reduces semantic disagreements or evaluator defects;
- preserves exact source identity through machine-checkable records;
- supports independently written, behaviorally equivalent solutions;
- exposes failures that textual or curator-authored goldens miss.

The strongest evidence would compare artifact-first tasks with conventionally authored tasks using independent expert adjudication, measured curation cost, and evaluator false-accept and false-reject rates.

4. **It is a secondary methods contribution, with the schema details in the appendix.** The important idea is not “five fields.” It is the separation of distinct suitability claims, backed by hash-linked records, with `unknown` remaining fail-closed.

Make it paper-worthy by reporting empirical consequences: how many tasks a conventional single “ready” flag would incorrectly admit, how often records become stale, inter-auditor agreement, and whether another group can reproduce each state. Without that evidence, give it half a methods page and put the state machine and record formats in the appendix.

5. **Acceptance-making result:** on at least 30 Tier-1 tasks, including 20 non-canonical tasks, agents pass build/execution on **at least 70%** of runs but pass the complete semantic evaluator on only **10–40%**, with at least half of post-build failures attributable to refinement, negative traces, mutants, or fairness. That establishes a measurable gap between producing executable TLA+ and specifying the correct protocol. A **15-point or larger** paired difference between agents, with a lineage-resampled confidence interval excluding zero, would strengthen it but is not essential.

**Rejection-making result:** blinded experts submit independently written specifications that reviewers judge correct, but the evaluator rejects **10% or more**. That would show the oracle measures conformity to one representation or finite abstraction, not protocol correctness. No model result repairs that construct-validity failure.

6. **Yes, but only under strict conditions.** A zero headline can be informative if agents usually reach the semantic gates. It is not informative if they mostly fail packaging, SANY, or TLC termination.

To make zero publishable, show:

- blinded experts pass at least 90–95%;
- agents pass build/execution on at least 70%;
- failures concentrate in interpretable semantic gates;
- candidates distinguish some mutants and traces, producing a graded capability profile;
- prompt-sufficiency adjudication finds no missing operational requirements;
- controlled repair experiments show whether counterexamples let agents correct failures.

Report gate-survival curves, failure taxonomy, budget trajectories, and representative redacted errors. With only six tasks, 0/18 runs per agent still gives a very weak task-level conclusion. Do not market it as “models cannot write formal specifications.”

7. **You are not asking enough about construct validation and operational readiness.**

First: can two independent experts reconstruct acceptable but structurally different specifications from each prompt? This is the decisive prompt-sufficiency and oracle-flexibility test.

Second: what are the evaluator’s measured false-positive and false-negative rates on expert solutions and deliberately flawed solutions? Self-generated mutants can overfit the evaluator to its own mutation model.

Third: the proposed general command does not solve the main scaling problem. The repository says that it cannot generate golden submissions, hidden properties, semantic mutants, or fairness cases. It estimates roughly one curator-day per cheap task. The 20 candidates have no golden submissions ([scope analysis](/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/reaper-workspace/notes/evaluator-generation-scope.md:287)).

Fourth: the six evaluator-complete tasks have `semantic_validation: unknown`, while the 20 semantically validated tasks are disjoint from them ([candidate analysis](/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/reaper-workspace/notes/evaluator-generation-scope.md:493)). Resolve that before calling Tier 1 fully validated.

Finally, freeze the budget definition before spending money. The current harness policy calls **250,000 tokens** the official accounting limit, while **20 million** is a safety ceiling ([HARNESS.md](/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/docs/HARNESS.md:173)). Your planned 20-million-token official budget conflicts with the repository’s source of truth.
