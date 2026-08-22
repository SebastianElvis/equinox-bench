# Dataset curation

This document defines the dataset strategy and properties. It also defines
source validation, the task-package schema, and the curator process. Read
[`ARCHITECTURE.md`](ARCHITECTURE.md) first for the terms and the two processes.

![Dataset construction](assets/dataset-pipeline.svg)

Read the figure from the external repositories to the released dataset. Each
block states how many tasks exist at that point. Each arrow states the
operation that carries the tasks to the next block. One gate admits a task, so
the figure shows only what that gate removes. A task that fails the gate stays
as a recorded defect. The last step draws the prompt rule: the curator writes
the prompt from the natural-language documents, and the source module becomes
the hidden scoring reference. No arrow runs from the module to the prompt. The
analysis row holds the records that support the dataset properties.

## Contents

- [1. Source import strategy](#1-source-import-strategy)
- [2. Dataset properties](#2-dataset-properties)
- [3. Source validation rules](#3-source-validation-rules)
- [4. Task-package schema](#4-task-package-schema)
- [5. Curator workflow](#5-curator-workflow)
- [Update the diagram](#update-the-diagram)

## 1. Source import strategy

TLA-AgentBench does not scale by independently writing protocol transition
systems. Every task pins an executable TLA+/PlusCal specification that another
project authored and maintains. The evaluator scores a candidate against that
pinned source module. The benchmark writes no reference specification of its
own.

The benchmark may add only:

- a mechanically generated module namespace and observable adapter module;
- finite TLC configurations when the source project supplies another
  verification tool or no runnable configuration;
- a source adapter that maps the candidate names onto the source module names;
- a structured natural-language prompt derived from a source paper,
  design document, README, RFC, implementation documentation, or issue.

Curators may not invent or repair protocol transitions. If a source
specification
does not execute or lacks enough operational detail, record the applicable
property as `not_satisfied`. Do not complete the specification.

### Why this is sustainable

The unit of curation becomes an existing, reviewed specification root plus its
dependency closure, documentation, configurations, and properties. Curation
is then dominated by source checks, packaging, bounded execution, and prompt
derivation instead of protocol reimplementation.

This also improves construct validity. The scoring reference is the pinned
source module itself. The evaluator therefore compares a candidate with another
project's reviewed design, not with one benchmark curator's
interpretation of a paper. No benchmark author stands between the source and
the score.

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
The project must review these remaining repositories. Apply strict license,
configuration, documentation, execution, and lineage checks.

A few existing datasets informed this landscape but are not reused directly:
[FormaLLM](https://github.com/LUC-AI4FM/FormaLLM) contains 205 modules
extracted from TLA+ Examples and is useful ingestion tooling and a
contamination fingerprint, but contributes no new lineages.
[FM-Alpaca](https://huggingface.co/datasets/fm-universe/FM-alpaca) and
[FM-Bench](https://huggingface.co/datasets/fm-universe/FM-bench) contain TLA
slices derived mainly from TLA+ Examples, and their distilled prompts must not
be reused for private tasks.
[phanerozoic/TLA-Plus](https://huggingface.co/datasets/phanerozoic/TLA-Plus)
provides a structured declaration/dependency index for the 408 Examples files
but no new behavior roots. SysMoBench contributes implementation traces and
conformance machinery, but its public prompts are too contaminated for direct
reuse as private tasks.

### Import process

The first review covers many sources. It records tasks that have source
records and their property states. The fast checks cover a reusable license, a pinned
executable root, sufficient documentation, one bounded execution, a
rationale, and lineage deduplication. Later work adds the prompt, the behavior
contract, the finite configuration that the evaluator reads, and expert review.
Each result updates one task property. No agent score changes these
properties.

The process has two stages.

1. **Validate the source.** Find repositories through the curated
   catalog and the GitHub API. Record a `not_satisfied` property for forks,
   mirrors, generated language-model-generated specifications, missing licenses, and isolated snippets
   without stable documentation. Pin the repository, commit, root module,
   dependency closure, configuration, license, and source documentation. Classify
   behavior roots. Helper, model-check, and refinement modules do not qualify.
   Reproduce the source module SANY/TLC/Apalache/TLAPS result inside the bounded
   budget. Generate the benchmark namespace and the opaque observable aliases
   mechanically. The source module transition relation remains byte-identical.

   The stage outputs a validated transition system. A root becomes eligible to
   become a task only after it passes all of stage 1.

2. **Construct the task.** Build two parts around the validated
   transition system:

   - *The prompt and the observable interface.* A curator writes them from
     source documentation, under a recorded source-to-sentence mapping. Do not use
     TLA comments, TLA identifiers, pseudocode, citations, protocol names, or
     module names.
   - *The scoring reference inputs.* Write the source adapter in
     `hidden-eval-data/source-adapter.yaml` and the finite configuration
     in `hidden-eval-data/behavior.cfg`. The evaluator reads both files
     to compare a candidate with the pinned source module. The curator adds
     no reference specification, because the source module is the reference.

   Read [Independent construction](#independent-construction) for the prompt
   rule.

The strict source-derived run is a task sanity check. It checks the source
build, source execution, multiple-state reachability, the positive behavior
comparison, and the negative controls under one fixed resource profile. It
does not prove prompt-to-source alignment. A separate task-definition audit
checks the prompt and the observable interface against the source records.
Both checks must pass before the dataset calls a task solvable.

A release check closes stage 2. A failed prompt review adds a hash-bound
negative record. Read [Release check](#release-check) for the checks.

Record the result of each check in the applicable task property. Do not derive
one general ready state.

The process writes one task package at `dataset/tasks/<task_id>/`. Stage 1
creates the package. Stage 2 fills it in place. Only `dataset/metadata.yaml`
and the paper source inventory `paper/tables/source-inventory.tex` come after
the process. `uv run tlacurator sync` generates both files from the task
manifests. The source inventory lists each source project, each pinned
revision, each license identifier, and the number of packages that import the
revision.

### Task identity and variants

A distinct lineage requires a different operational algorithm in the source
project.
Multiple files, configurations, or refinements of one algorithm do not create
new lineages.

A variant in the same lineage is allowed only when it already exists in the
source project as:

- a historical commit with different behavior;
- a documented protocol version or KIP/RFC;
- a correct/buggy pair retained by the project;
- a refinement level with a materially different transition boundary;
- an source fault, delivery, fairness, or consistency-mode model.

Benchmark authors will no longer invent behavior variants.

### Contamination control

A source import policy pins a public source module. The scoring reference
is therefore public, and the benchmark cannot hide it. Private tasks reduce
the residual risk with:

- obscure and industrial sources in addition to canonical examples;
- opaque task IDs and mechanically generated observable aliases;
- prompts derived independently from prose rather than TLA comments;
- no protocol title, repository, authors, DOI, module names, or distinctive
  identifiers in agent-visible material;
- offline evaluation and hidden source/path metadata;
- lexical matching against public specs and papers;
- a curator-only source adapter, finite configuration, and analysis record.

Canonical teaching datasets are reserved primarily for public development and
anchor tasks.

### Capacity conclusion

The verified named sources provide approximately 100 defensible roots. The
remaining GitHub repositories still require review. Unverified source entries
remain explicit gaps. Property filters can select a fixed allocation for an
experiment. Agent scores do not replace tasks or change source validation.
Curators must not write protocol specifications. Cosmetic helper or
configuration copies are also prohibited.

## 2. Dataset properties

Every task declares four compact dataset-suitability properties in
`hidden-eval-data/manifest.yaml`. The generated `dataset/metadata.yaml` collects these properties
for filtering. The metadata does not classify a task as ready or not ready;
different experiments can require different property values, and the
[source validation rules](#3-source-validation-rules) below explain what
populates each one.

Each property takes one of three states:

- `satisfied`: current hash-linked analysis supports the property;
- `not_satisfied`: current analysis shows that the property does not hold; or
- `unknown`: the required analysis is absent or incomplete.

Missing required analysis is always `unknown`. It is never an implicit pass.

| Property | Meaning | Analysis location |
|---|---|---|
| `source_record` | The pinned source, license, and imported file hashes are present. | `hidden-eval-data/manifest.yaml` (`source_record`, `local_files`) and the imported files under `upstream/` |
| `bounded_execution` | The pinned source has a recorded bounded execution result that reached every declared action. | `analysis/bounded-execution.yaml` and `task-input/interface.yaml` |
| `bounded_behavior_comparison` | A source-derived positive control completes both behavior directions in the declared budget. | `analysis/bounded-behavior-comparison.yaml`, `hidden-eval-data/source-adapter.yaml`, and `hidden-eval-data/behavior.cfg` |
| `task_definition` | A current audit confirms that the prompt and the observable interface match the source records. | `analysis/task-definition.yaml`, the prompt at `prompt_path`, `task-input/interface.yaml`, the source adapter, the behavior configuration, and the source documents |

`src/tla_dataset_curator/build_metadata.py` derives all four states. It is the
definition. These rules follow it.

The curator reads `source_record` from the manifest and the imported bytes.
A provisional license identifier gives `unknown`. An empty `local_files` list
gives `unknown`. An absent imported file gives `not_satisfied`. An imported
file whose SHA-256 differs from the manifest gives `not_satisfied`. Only a
complete and matching import gives `satisfied`.

The curator reads `bounded_execution` from `analysis/bounded-execution.yaml`.
An absent report gives `unknown`. A report whose recorded `inputs` digests no
longer match the current package records gives `unknown`, because the record
is stale. A report with no final result gives `unknown`. Invalid YAML gives
`not_satisfied`. A report that ran no finite configuration gives
`not_satisfied`. A recorded run that did not pass gives `not_satisfied`. Only a
current report of a passed run gives `satisfied`. A bounded execution is not
behavior validation. It states that the pinned source runs. It does not state
that a candidate agrees with the pinned source.

The reachability check reads the observable interface. A package without that
interface gives `unknown`, even when every other check passed. The run measured
no declared action, so the report describes an unmeasured task. Write the
observable interface first. Then run the bounded execution.

The check separates two results that look the same in a count. TLC reports one
coverage line for every leaf action of the next-state relation. It gives a leaf
that never fires an explicit zero. It reports no line for a definition that is
not a leaf, such as an operator that only disjoins other actions. A declared
action with a zero count is unreachable at this finite configuration, and the
check fails. A declared action that TLC does not report is unmeasured, and the
check stays undecided.

The curator reads `bounded_behavior_comparison` from
`analysis/bounded-behavior-comparison.yaml`. An absent or stale report gives
`unknown`. A malformed current report is an explicit validation error. Only a
source-derived positive control that passes both directions gives `satisfied`.
An explicit `resource_limit` gives `not_satisfied`. A behavior mismatch or an
infrastructure error gives `unknown` and requires investigation. The record
binds the package inputs, generated control, TLA+ JAR, evaluator code, and
scored resource profile by SHA-256. Do not reduce a source bound to make this
property pass.

The curator reads `task_definition` from the manifest, the prompt, the
observable interface, and `analysis/task-definition.yaml`.
A curator status earlier than `prompt_ready` gives `unknown`. A task that
declares no observable interface gives `unknown`. A ready status with an
absent prompt file gives `not_satisfied`. The structural result is `satisfied`
when the status is `prompt_ready` or later, the prompt exists, and the task
declares an observable interface in either shape. A committed
`task-input/interface.yaml` satisfies the interface rule. An `observable`
block in `hidden-eval-data/manifest.yaml` also satisfies it.

An absent audit gives `unknown`. The audit binds the source record, prompt,
interface, source adapter, behavior configuration, and each source document by
SHA-256. A positive audit records exact prompt and source text for each
source-to-sentence mapping. The validator checks that the mapped text exists in
the bound files. A current positive audit gives `satisfied`. A current negative
audit gives `not_satisfied`. A stale audit gives `unknown`. A malformed audit is
an explicit validation error. Read [File layout](#file-layout) for the
interface shapes.

The current dataset holds 207 committed task packages. `dataset/metadata.yaml`
records 201 tasks with `source_record: satisfied` and 6 with `unknown`. It
records 118 tasks with `bounded_execution: satisfied`, 81 with
`not_satisfied`, and 8 with `unknown`. It records 4 tasks with
`bounded_behavior_comparison: satisfied`, 2 with `not_satisfied`, and 201 with
`unknown`.
This state does not mean that they are suitable. It records 205 tasks with
`task_definition: satisfied`, 1 with `not_satisfied`, and 1 with `unknown`.

Detailed counts and findings stay in the referenced analysis. They do not
become more top-level properties. Every `README.md` contains a generated
table of these records and a generated list of open gaps; these sections
summarize the current machine records but do not replace them. Synchronize
them with `uv run tlacurator sync`.

Every `hidden-eval-data/manifest.yaml` records the four properties directly:

```yaml
dataset_properties:
  source_record: satisfied
  bounded_execution: satisfied
  bounded_behavior_comparison: satisfied
  task_definition: satisfied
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
  --require bounded_execution=satisfied \
  --require bounded_behavior_comparison=satisfied \
  --require task_definition=satisfied \
  --agent codex \
  --dry-run
```

The options form a conjunctive filter. Omit all `--require` options to select
all tasks. The batch plan records the metadata hash and the exact filter.

A scored plan requires `bounded_behavior_comparison=satisfied`.
Plan schema 5.0 requires `evaluator_profile_sha256`,
`evaluator_rootfs_sha256`, and `evaluator_runtime_sha256`.
The scorer rejects an older plan or a plan without these bindings.

## 3. Source validation rules

This section explains how we record whether an open-source TLA+ project can
support a benchmark task. A `.tla` file alone is not sufficient. A benchmark
task needs sufficient source records to run, understand, and redistribute the
specification without new protocol logic.

The rules protect three parts of the benchmark:

1. **Correctness:** the pinned source module is the scoring reference, so it
   must run and must be the algorithm that the task describes.
2. **Reproducibility:** another team must be able to run the same
   specification.
3. **Legal release:** we must be allowed to publish the required files.

Do not assign one readiness level to a task. Each of the checks below records
its result in one of the three [dataset properties](#2-dataset-properties)
above, using the same `satisfied` / `not_satisfied` / `unknown` states. An
experiment selects the exact property states that it needs.

### Required checks and their reasons

#### 1. Explicit license

**Rule:** The exact source revision must contain a license that allows the
required use and redistribution. Set `source_record` to `not_satisfied`
when a repository has no license.

**Reason:** Public GitHub access does not grant redistribution rights. The
benchmark must ship the source module, configuration, dependency files, and
license notice. Guessing the license creates release risk.

**Records:** License identifier, path, URL, and file hash.

#### 2. Executable TLA+ or PlusCal root

**Rule:** The project must provide a complete TLA+ module, or PlusCal source
that translates with the pinned translator. Pseudocode, proof fragments, and
partial modules do not satisfy this check.

**Reason:** A partial model would force us to write missing protocol behavior.
That would change the source and make the source record incorrect.

**Records:** Root module path, module name, and source hash.

#### 3. Complete dependency set

**Rule:** Every non-standard module needed by SANY and TLC must exist at a
pinned revision. Module names and flattened file names must be unique.

**Reason:** Missing or changing dependencies can change behavior and make the
result impossible to reproduce.

**Records:** Dependency paths, revisions, hashes, and license records.

#### 4. Source finite configuration

**Rule:** The project must provide a committed finite TLC configuration or an
equivalent finite adapter module. We do not create a new scope only to make
the task run.

**Reason:** Finite constants and overrides affect protocol behavior. A bound
chosen by us may remove failures, phases, or fault cases.

**Records:** Config path and hash, constants, overrides, constraints, and run
instructions.

#### 5. Source correctness properties

**Rule:** The finite TLC configuration must check at least one meaningful invariant or
temporal property supplied by the project. `TypeOK` alone does not satisfy
this check.

**Reason:** Properties state intended behavior. A project that checks a
meaningful property has thought about the algorithm, and the curator can write
the prompt properties section from that record.

**Records:** Property names, kinds, source paths, config directives, and
expected failing variants.

#### 6. Useful protocol documentation

**Rule:** The project must explain the algorithm, state machine, implementation
mapping, paper, RFC, or design problem well enough to write a standalone prompt.

**Reason:** If the only description is TLA+ code, curators may copy its
structure into prose or misunderstand the algorithm.

**Records:** Stable links to a README, design document, paper, RFC, or source
comments.

#### 7. Pinned revision

**Rule:** Every accepted file must come from one recorded commit or release.
Branch names such as `main` are not stable records.

**Reason:** A moving branch can change the model, property, license, or runtime
after results are published.

**Records:** Full commit hash or release digest.

#### 8. Successful bounded run

**Rule:** SANY must load the task. TLC must finish the selected exhaustive model
within 120 seconds during source screening. Final tasks must meet the tighter
limits in each task manifest.

**Reason:** A config file is not proof that a model still runs. Tool changes,
missing files, large state spaces, and stale instructions are common.

**Records:** Tool version and hash, command, exit code, duration, generated
states, distinct states, depth, and checked properties.

#### 9. Relevant concurrent or distributed behavior

**Rule:** The task must model communication, failures, replication,
synchronization, shared-memory interleavings, recovery, scheduling, or another
in-scope concurrent behavior. Set `task_definition` to `not_satisfied` for a
sequential puzzle.

**Reason:** General TLA+ exercises would consume category allocations and make the
benchmark score hard to interpret.

**Records:** Domain, category, participants, communication or memory model,
fault model, and concurrency mechanism.

#### 10. Independent behavior lineage

**Rule:** Different configs, encodings, bug/fix pairs, or small parameter
changes do not become separate lineages. They may become variants only when the
protocol behavior change in a useful and documented way.

**Reason:** Counting small copies inflates dataset size, narrows coverage, and
breaks independence assumptions in statistical analysis.

**Records:** Lineage ID, related roots, deduplication decision, and variant
reason.

#### 11. Prompt suitability

**Rule:** Curators must be able to describe the specification in clear natural language
without TLA+ fragments, source-only identifiers, or hidden assumptions.

**Reason:** If source code is needed to understand the prompt, the task does not
test natural-language formalization. Missing assumptions also create unfair
failures.

**Records:** Main assumptions, state, transitions, faults, fairness,
properties, observable interface, and `analysis/task-definition.yaml` for a
confirmed prompt defect.

#### 12. No benchmark-authored protocol repair

**Rule:** We may write adapters, wrappers, prompts, source adapters, and
finite configurations. We may not add missing protocol transitions,
invariants, or arbitrary finite bounds to satisfy a property.

**Reason:** Mechanical packaging work preserves source behavior. Protocol
repair makes the benchmark team the author of the scoring reference.

#### 13. Auditable independent authorship

**Rule:** The exact source module path must have an auditable history
independent of the language-model families evaluated by this benchmark. Reject a source
when its TLA+ or configuration commits name Codex, Claude, Fable, or another
evaluated language model as an author or co-author. Also reject a fresh mirror that
hides the original path history unless independent source record can be
established.

**Reason:** The evaluator scores against the source module, so a
model-generated source module creates circular evaluation. The same model
family may reproduce its earlier output, style, mistakes, or identifiers. This
can inflate scores. A language-model-generated module is less reliable than a reviewed
human-written specification or a long-lived project specification. A hidden history prevents the
same check.

**Records:** Path-specific commit history, author names and dates, commit
messages, AI co-author markers, original repository links, and any paper or
implementation review record.

### Defect reasons

Property observations use stable defect codes:

- `missing_license`
- `missing_executable_root`
- `missing_dependency`
- `missing_finite_config`
- `missing_meaningful_property`
- `missing_protocol_docs`
- `unbounded_or_over_budget`
- `unsupported_tool_behavior`
- `out_of_scope`
- `duplicate_lineage`
- `prompt_not_self_contained`
- `prompt_source_mismatch`
- `private_source_material`
- `runtime_failure`
- `ai_authorship_risk`
- `unauditable_authorship_history`

Keep negative results in the task package. Check the properties again after
the source project changes. Use `unknown` when records are missing, and
`not_satisfied` when records show a defect; never compute one source validation
Boolean or one weighted score. An experiment can require any conjunction of
property states. Domain and category counts are experiment targets, not task
properties. Never weaken a source check or create missing protocol behavior
to preserve a percentage.

## 4. Task-package schema

Every benchmark task lives at `dataset/tasks/<task_id>/` and is described
by one `hidden-eval-data/manifest.yaml` manifest validated by `TaskSpec`. Directory placement no
longer encodes maturity or visibility; the manifest's `split` and
`curator_status` fields do.

Validate any package with:

```console
uv run tlabench validate-task dataset/tasks/<task_id>
```

The command takes one task path and no other option. It validates the whole
package, including hidden evaluator records when they are present.

### File layout

Every task package uses this layout:

```
dataset/tasks/<task_id>/
  README.md                     # human-readable curator record
  upstream/                     # immutable imported source files
  analysis/                     # curator analysis records
    bounded-execution.yaml      # backs the bounded_execution property
    task-definition.yaml        # prompt-to-source audit
    model/                      # optional curator source-run model files
  task-input/                   # files that define the agent task
    prompt.md                   # scored prompt
    interface.yaml              # optional public interface
    configurations/             # optional candidate configurations
    files/                      # optional additional agent-visible files
  hidden-eval-data/             # private manifest and evaluator inputs
    manifest.yaml               # machine-readable task and source record
    source-adapter.yaml         # optional public-to-source name mapping
    behavior.cfg                # optional behavior comparison scope
```

`README.md` is required for every task. It is the human entry point for the
task package. It explains the task, its dataset value, its criteria, its
behavior discriminators, its scope, and its source record. It also contains a
generated summary of the dataset-property records. The rationale never
replaces an executable configuration or a machine record.

A task declares its observable interface in one of two shapes. A committed
`task-input/interface.yaml` names the observable names and signatures only. An
`observable` block in `hidden-eval-data/manifest.yaml` names the same things and adds a TLA+ type
and a description for each one. `src/tla_agent_bench/interface.py` resolves
both shapes for the task reader and the evaluator. A committed
`task-input/interface.yaml` wins when a package holds both. Of the 207
committed task packages, 206 hold this file. The one task that lacks it keeps
`task_definition: unknown`.

Use `task-input/interface.yaml` for an intake-stage task that does not yet have the full
`observable` mapping in `hidden-eval-data/manifest.yaml`. Do not add source records, hashes, checker
settings, or limitations to this file. Those facts belong in `hidden-eval-data/manifest.yaml`, the
analysis records, or `README.md`.

Use this schema:

```yaml
schema_version: '1.0'
task_id: example-task
interface:
  constants: [Node]
  variables: [state]
  actions: [Step(node)]
  operators: [Init, Next, Spec, TypeOK, Safety]
```

Keep the four interface lists separate. Each list has a distinct evaluator
meaning. Do not repeat a symbol in a second record to give its source location.
The pinned source record supplies that information.

`README.md` uses these exact sections in this order:

1. `Summary`
2. `Why selected`
3. `Criteria`
4. `Records`
5. `Source record`

Use the fixed bold labels in the template. The `Criteria` section contains
`Required behavior`, `Behavior discriminators`, and `Scope and assumptions`.
The `Records` section contains the generated property table and `Known gaps`.
The `Source record` section ends with `References`.

Use this presentation:

```markdown
# Human-readable task title

## Summary

Describe what the task models.

## Why selected

Explain the capability that the task adds to the dataset.

## Criteria

**Required behavior.**

Describe task criteria that are based on the source documentation.

**Behavior discriminators.**

Describe plausible near-miss behavior.

**Scope and assumptions.**

Describe abstraction assumptions and finite check scopes.

## Records

<!-- The curator tool writes the property table here. -->

**Known gaps.**

<!-- The curator tool writes the gap list here. -->

## Source record

Describe the pinned source, derivation, and license.

**References.**

- Add at least one immutable HTTPS source link.
```

Run `uv run tlacurator sync` after records or property states
change. Do not edit text between the `tlacurator:records` or
`tlacurator:gaps` markers.

`task-input/configurations/` and `task-input/files/` contain optional public
inputs. The runner copies them into the candidate workspace. `analysis/`
contains only curator records that support the human summary in `README.md`.
The evaluator reads `hidden-eval-data/source-adapter.yaml` and
`hidden-eval-data/behavior.cfg`. A package that omits either file has
no behavior-scoring reference. The evaluator reports an error instead of
using a permissive default. Do not add a missing file only to make an
unqualified task pass.

### Common manifest

```yaml
schema_version: "1.0"
task_id: source-protocol-family
prompt_version: "1.0"
split: unassigned                 # unassigned | dev | private
domain: distributed               # distributed | concurrent
category: consensus_smr
difficulty: null                  # anchor | medium | hard | expert
source_record:
  source_id: source-project
  lineage: independent-protocol-lineage
  repository: https://github.com/owner/repository
  commit: 0123456789abcdef0123456789abcdef01234567
  root: specifications/Protocol.tla
  configs:
    - specifications/Protocol.cfg
  documents:
    - specifications/README.md
  module_search_paths: []
  external_sources: []
  license:
    identifier: Apache-2.0
    url: https://github.com/owner/repository/blob/0123456789abcdef0123456789abcdef01234567/LICENSE
    source_path: LICENSE
local_files: []
prompt_path: task-input/prompt.md  # optional; defaults to this path
constants: {}
observable: null
configurations: []
allowed_modules: []
has_liveness: false
has_fault_model: false
multiphase: false
dataset_properties:
  source_record: unknown
  bounded_execution: unknown
  task_definition: unknown
curator_status: inventoried
notes: ""
```

`category` is a closed, underscored taxonomy and must agree with `domain`.
`split` is always explicit: `unassigned` means the task has not yet been
routed into development or private evaluation.

### Immutable source record

The `source_record` mapping pins a full Git object ID, executable root, checker
configurations, prompt documents, license, optional module-search paths, and
separately licensed external dependencies. After import, every copied byte has
a `local_files` record:

```yaml
local_files:
  - source_id: primary
    role: root
    source_path: specifications/Protocol.tla
    local_path: upstream/specifications/Protocol.tla
    sha256: 0123... # 64 lowercase hexadecimal characters
curator_status: source_validated
```

Local imported-file paths must stay below `upstream/`. Validation rejects missing
files, hash mismatches, duplicate paths, path traversal, symlink escapes,
undeclared external sources, and incomplete dependency or license ledgers.

Validate a task whose manifest is at `curator_status: inventoried` with:

```console
uv run tlacurator validate-source inventory.yaml \
  --checkout /path/to/source-checkout \
  --external-checkout community-modules=/path/to/community-modules-checkout \
  --output /path/to/staging/task-id
```

The command runs all of stage 1. It copies the pinned dependency closure,
configurations, documents, and licenses byte-for-byte. It never repairs,
normalizes, or rewrites protocol behavior. It then runs the bounded execution
and writes `analysis/bounded-execution.yaml` into the package.

The command attests the toolchain before it writes anything, so a missing or
unpinned JAR cannot leave a incomplete package. It exits with status 2 when
the bounded execution does not pass. The failed result stays recorded as
`diagnostic_passed: false`; it never becomes an absent record.

### Workflow progress

The work statuses have this fixed order:

1. `inventoried`
2. `source_validated`
3. `prompt_ready`
4. `planned`
5. `draft`
6. `audited`
7. `released`

One command runs all of stage 1. A package therefore moves from `inventoried`
to `source_validated` in one step. The `source_validated` status records that the import and
the bounded execution both ran. It does not record that they passed. Read the
`bounded_execution` property for that result.

The first three statuses cover stage 1 and the start of stage 2. Once a task
reaches `planned`, it must declare an observable interface and small, medium,
and edge configurations. The last two statuses record the release check:
`audited` states that the task passed the check, and `released` states that the
task is published.

`curator_status` records work progress. It does not state that a task is
suitable for an experiment: manifest maturity does not imply suitability for
every experiment. Use the [dataset properties](#2-dataset-properties) to
select tasks for an experiment, and keep incomplete checks as `unknown`.

`prompt_ready` and later statuses require the prompt contract that is based on the source documentation.
The prompt must contain the prescribed model, state, interaction, transition,
fault, fairness, property, observable-interface, and deliverable sections
without embedded TLA+ code. The prompt must not contain a source-record
section, a URL, a DOI, or a public repository location.

## 5. Curator workflow

Create a task package as soon as you start work. Record incomplete suitability
checks as `unknown` in `hidden-eval-data/manifest.yaml`. Do not keep a separate candidate registry.

### Source review

Record the DOI, venue, year, stable source URL, exact license, lineage,
assumptions, claimed properties, and degree of public TLA+ exposure. Record
`not_satisfied` when records show a suitability defect. Record `unknown`
when the source lacks sufficient records. Keep the reason in the generated
property observation.

Record the result of each suitability check in the three dataset properties.
Experiments select tasks with direct property filters. The project does not
use one source validation score or one qualified state.

### Independent construction

1. Expert A creates `dataset/tasks/<task>/hidden-eval-data/manifest.yaml` and pins the source
   module.
2. A curator writes the prompt from source documentation. The curator works from the
   paper, README, RFC, design document, or issue. The curator does not copy
   source module TLA+ text, source module comments, or source module identifiers into
   the prompt. Record the source-to-sentence mapping.
3. Use the prompt sections Protocol Model, State, Communication, Transitions, Faults,
   Fairness, Properties, Observable Interface, and Deliverables.
4. Do not include pseudocode, TLA+ fragments, citations, protocol names, or
   distinctive identifiers in a scored prompt. Do not include a source-record
   section, a URL, a DOI, or a public repository location.
5. Add a curator-only `README.md`. Use the exact sections `Summary`, `Why
   selected`, `Criteria`, `Records`, and `Source record`. Use the fixed bold
   labels from the template. Explain what the task models. Explain what
   capability it adds to the dataset. Describe the criteria that are based on the source documentation,
   near-miss behavior, finite scope, and abstraction assumptions. Record the
   source and license basis. Run `uv run tlacurator sync` to create
   the generated records text. Do not edit generated text between its
   markers. The file is required by package validation. The runner never
   copies it into the agent workspace.

### The scoring reference inputs

The evaluator compares a candidate with the pinned source module. It reads two
curator-written files for that comparison:

- `hidden-eval-data/source-adapter.yaml` maps the candidate names onto
  the source module names. For an aliased task, `source_variables` maps each
  private source variable to its public `V<n>` alias. `source_actions` and
  `source_operators` hold the equivalent maps for generated action and operator
  aliases. The source build probe uses these private maps when it checks the
  public interface against the unchanged source module.
- `hidden-eval-data/behavior.cfg` bounds the comparison to a finite
  model.

`tla/behavior.py::evaluate_task_behavior` reads both files and reports one
verdict per direction. `source_behavior_in_candidate` answers the
required-behavior check. `candidate_behavior_in_source` answers the
extra-behavior check. Read
[the scoring contract](EVALUATION.md#1-scoring-contract) for the full five checks.

A curator writes no reference specification and no per-task check data. The
source module is the reference. Do not add a benchmark-authored transition,
invariant, or finite bound to make a comparison pass.

Concurrent TLC processes once shared one temporary directory. SANY unpacks the
standard modules there, so two processes read and wrote one `Sequences.tla`.
A sweep then failed with a missing standard module or a null parse result.
The toolchain now gives each process its own temporary directory, so a
concurrent sweep no longer corrupts a parse.

Raise `--jobs` only as far as the host holds. Each process takes its own heap,
and independent TLC processes still contend for local liveness and RMI
resources. A bounded source-execution record uses one TLC worker. A behavior
suitability record runs serially in the scored container and uses the scored
8-worker profile.

### Release check

The release check closes stage 2. Each check confirms that the task is
complete. Write `analysis/task-definition.yaml` for every prompt audit. Do not
use this record for an evaluator or candidate failure.

Use this strict negative-record shape:

```yaml
schema_version: '1.0'
kind: task_definition_review
task_id: example-task
verdict: not_satisfied
reason: prompt_not_self_contained
explanation: The prompt omits a required observable meaning.
mappings: []
inputs:
  source_record_sha256: 0123... # 64 lowercase hexadecimal characters
  prompt_sha256: 0123...
  interface_sha256: 0123...
  source_adapter_sha256: 0123...
  behavior_config_sha256: 0123...
  source_documents:
    - path: upstream/docs/protocol.md
      sha256: 0123...
```

Use `verdict: satisfied` and `reason: prompt_matches_source` only after the
audit checks the complete prompt. Add one or more exact mappings:

```yaml
mappings:
  - prompt: Each accepted request eventually receives a response.
    source_document: upstream/docs/protocol.md
    source: Every request eventually obtains a reply.
```

The mapped prompt text must exist in the prompt. The mapped source text must
exist in the named source document. The audit verdict confirms the semantic
correspondence. The text check keeps the verdict bound to the reviewed text.

Use package-relative source-document paths. Do not use an absolute path or
`..`. List each path once. The metadata builder recomputes every digest. A
changed input makes the review stale.

Run the pinned source module through the five checks as the reference
submission. It must pass every check. A failed reference run is a dataset defect
to investigate, not a candidate failure to suppress. Correct the defect in
stage 2, then run the check again. Record the resolution before you retry.

Separate an infrastructure error from a protocol failure at this check. A check
that the evaluator could not complete reports `infrastructure_error`. That
result states that the evaluator failed, not that the reference failed. Repair
the infrastructure and run the check again.

Run the source-derived positive controls with:

```sh
uv run tlacurator calibrate-references \
  dataset/tasks/<task> \
  --evaluator-image IMAGE_ID \
  --write-property-records \
  --output reference-calibration.json
```

The command rewrites the unchanged source root under the public names. It then
runs all five gates in the resolved evaluator image. The image must carry the
evaluator-code digest for the current checkout. The task record stores the
immutable control image ID, its evaluator-code label, and two image digests.
One digest binds the ordered root filesystem layers. The runtime-image digest
also binds the normalized image configuration, operating system, and
architecture. The normalization excludes only the source-revision label. The
image does not need to equal the later campaign image. A strict campaign image
must have the same evaluator code and both image digests.

The record binds the selected small configuration and `task-input/files`. It
binds the complete control submission. The submission contains `Solution.tla`,
`Solution.cfg`, and `submission.json`. It also contains each exact non-root
module in the pinned source dependency closure. The manifest declares these
modules as auxiliary files. The evaluator must return the same
submission digest that the curator computes.

A schema 3.0 record binds two task digests. The
`control_input_task_digest` names the exact task copy that entered the
evaluator. The evaluator must return this same digest. New controls send the
canonical task form, so their two task digests match. An amended legacy input
can differ from the canonical current form. Its reconstruction and amendment
receipt validate that difference. The
`control_task_digest` names the same canonical form of the current task
package. To build this form, the curator removes the output record. It then
sets the comparison property and the generated rationale blocks to the
no-record state. Thus, `tlacurator sync` can update the real manifest and
README without making the control stale. The record also binds the source
commit from the control image label, the curator writer code, the evaluator
code, the resource profile, and the TLA+ Tools JAR. Keep an infrastructure
failure distinct from a resource limit and a behavior mismatch.

The strict `amend-behavior-records` command migrates the six audited final
schema 2.0 records to schema 3.0. It does not run TLC. It reconstructs the
exact task bytes from the recorded source commit and the saved README
snapshots. It requires the reconstructed digest, the calibration checks, the
image identity, and the prior amendment receipt to match. It writes a new
receipt that binds each input path and digest. A mismatch stops the amendment.

The legacy positive control is a diagnostic. A prospective scored plan uses
its strict task record as an admission property. The evaluator builds the
control by rewriting the pinned source, and a
source module that a thin `INSTANCE` wrapper hides offers no definition to
rewrite. That property belongs to the rewriter, not to the task, and it does
not change whether the evaluator can score a submission for that task. Scoring
needs the source adapter and the finite configuration, not the rewrite.

The command therefore records three outcomes. A control that passes reports
`buildable: true` and `behavior_pass: true`. A control the rewriter cannot
build reports `buildable: false`. A control that was built and did not pass
reports `behavior_pass: false`, and that is a dataset defect to investigate.
A behavior gate that a failed prerequisite blocks reports `not_run`. The
aggregate sets `behavior_equivalence_assessed` to `false` for that result.
Report the counts with the run. Preserve a frozen task set. Apply the property
only before a prospective plan freezes its task identities.

Run the source-derived negative controls with:

```sh
uv run tlacurator calibrate-controls \
  dataset/tasks/<task> --output behavior-control-calibration.json
```

The command makes two temporary candidates. One candidate removes all
nonstuttering steps. The required-behavior check must reject it. The other
candidate adds a finite, shape-changing step from an initial state. The
extra-behavior check must reject it. A shape change can also make the reverse
value comparison fail. The control record therefore permits either `pass` or
`behavior_mismatch` for the required-behavior check. It never permits an
infrastructure error. The command does not edit an imported source file. Run
the control for each scored task. Keep a control that the evaluator does not
detect as a dataset or evaluator defect.

The negative control uses the same source rewrite as the positive control, so
it covers the same packages. Its coverage is a subset of the scored set and it
admits no task. A control that the evaluator builds but does not detect stays
an error, because that result reports an evaluator defect.

Normalize identifiers, remove names and citations, and compare prompt n-grams
against paper text, source documentation, and public TLA+ datasets. A curator
does this comparison by hand. No command does it today. Human review remains
necessary because a low lexical match does not prove behavior decontamination.

Use `curator_status` only to track work and control publication. Use the
dataset properties to select tasks for an experiment.

The check does not measure whether the prompt alone determines the source module
transition system. The source-to-sentence mapping shows that the prompt comes
from source documentation. Benchmark results show prompt sufficiency after release:
if no submission ever passes a task, examine the prompt before you call the
task hard.

## Update the diagram

Update the figure in the same PR as the change. This is necessary when a
change adds, removes, renames, or reroutes a stage, an edge, or a boundary in
the figure. `CONTRIBUTING.md` gives the full test for an architecture-level
change.

Edit `docs/assets/dataset-pipeline.tex`. It is a TikZ picture and it is the
only source of the figure. The same file supplies panel (a) of Figure 1 of the
paper. It inputs `docs/assets/figure-style.tex`, which holds the shared colors
and node styles, so `pdflatex` must run inside `docs/assets`. Then run:

```sh
cd docs/assets
pdflatex dataset-pipeline.tex
pdftocairo -svg dataset-pipeline.pdf dataset-pipeline.svg
pdftocairo -png -r 150 -singlefile dataset-pipeline.pdf dataset-pipeline
rm -f dataset-pipeline.aux dataset-pipeline.log
```

`make -C paper figures` runs the same build.

Correct the text that describes the figure. Commit the `.tex` file, the PDF,
the SVG, and the PNG together.
