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

**Records:** Dependency paths, revisions, hashes, and license records.

#### 4. Upstream finite configuration

**Rule:** The project must provide a committed finite TLC configuration or an
equivalent upstream finite model wrapper. We do not create a new scope only to
make the task run.

**Reason:** Finite constants and overrides affect protocol behavior. A bound
chosen by us may remove failures, phases, or fault cases.

**Records:** Config path and hash, constants, overrides, constraints, and run
instructions.

#### 5. Upstream correctness properties

**Rule:** The finite model must check at least one meaningful invariant or
temporal property supplied by the project. `TypeOK` alone does not satisfy
this check.

**Reason:** Properties state intended behavior and support later hidden safety
and liveness gates.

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

**Reason:** General TLA+ exercises would consume category slots and make the
benchmark score hard to interpret.

**Records:** Domain, category, participants, communication or memory model,
fault model, and concurrency mechanism.

#### 10. Independent semantic lineage

**Rule:** Different configs, encodings, bug/fix pairs, or small parameter
changes do not become separate lineages. They may become variants only when the
protocol semantics change in a useful and documented way.

**Reason:** Counting small copies inflates dataset size, narrows coverage, and
breaks independence assumptions in statistical analysis.

**Records:** Lineage ID, related roots, deduplication decision, and variant
reason.

#### 11. Prompt suitability

**Rule:** Curators must be able to describe the model in clear natural language
without TLA+ fragments, source-only identifiers, or hidden assumptions.

**Reason:** If source code is needed to understand the prompt, the task does not
test natural-language formalization. Missing assumptions also create unfair
failures.

**Records:** Main assumptions, state, transitions, faults, fairness,
properties, and observable interface.

#### 12. No benchmark-authored protocol repair

**Rule:** We may write adapters, wrappers, prompts, trace checks, and hidden
tests. We may not add missing protocol transitions, invariants, or arbitrary
finite bounds to satisfy a property.

**Reason:** Mechanical evaluator work preserves upstream behavior. Protocol
repair creates a new golden spec owned by the benchmark team.

#### 13. Auditable independent authorship

**Rule:** The exact golden spec path must have an auditable history independent of
the model families evaluated by this benchmark. Reject a source when its TLA+
or configuration commits name Codex, Claude, Fable, or another evaluated model
as an author or co-author. Also reject a fresh mirror that hides the original
path history unless independent source record can be established.

**Reason:** A model-generated golden spec creates circular evaluation. The same
model family may reproduce its earlier output, style, mistakes, or identifiers.
This can inflate scores. A model-generated spec is less reliable than a
reviewed human artifact or a long-lived project artifact. A hidden history
prevents the same check.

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
- `unsupported_tool_semantics`
- `out_of_scope`
- `duplicate_lineage`
- `prompt_not_self_contained`
- `runtime_failure`
- `ai_authorship_risk`
- `unauditable_authorship_history`

Keep negative results in the task package. Check the properties again after
the upstream project changes. Use `unknown` when records are missing, and
`not_satisfied` when records show a defect; never compute one admission
Boolean or one weighted score. An experiment can require any conjunction of
property states. Domain and category counts are experiment targets, not task
properties. Never weaken a source check or create missing protocol semantics
to preserve a percentage.

## 4. Task-package schema

Every benchmark candidate lives at `dataset/tasks/<task_id>/` and is described
by one `task.yaml` manifest validated by `TaskSpec`. Directory placement no
longer encodes maturity or visibility; the manifest's `split` and
`curator_status` fields do.

Validate any package with:

```console
uv run tlabench validate-task dataset/tasks/<task_id>
```

Use `--private` only when validating the hidden checks, traces, mutants, and
fairness cases of a fully curated package.

### File layout

Every task package uses this layout:

```
dataset/tasks/<task_id>/
  task.yaml                     # manifest
  RATIONALE.md                  # curator-only task dossier
  prompt.md                     # scored prompt
  interface.yaml                # declared observable interface
  upstream/                     # immutable upstream ledger
  public/                       # optional; files copied into the candidate workspace
  analysis/                     # machine-readable dataset-property records
    bounded-execution.yaml      # backs the bounded_execution property
    semantic-validation/        # backs the semantic_validation property
      contract.yaml
      config.cfg
      identity.yaml
  evaluator/                    # private evaluator package (present only when curated)
    checks.yaml
    traces.yaml
    mutants.yaml
    fairness-lassos.yaml
    Check.tla, *.cfg            # flat, directly under evaluator/
    golden/Solution.tla
    mutants/                    # retained mutant sources and configurations
    audit.yaml                  # merged trace and mutant audit records
    generate_analysis.py
```

`RATIONALE.md` is required for every task. It is the human entry point for the
task package. It explains the task, its dataset value, its criteria, its
semantic discriminators, its scope, and its source record. It also contains a
generated summary of the dataset-property records. The rationale never
replaces an executable configuration or a machine record.

`interface.yaml` contains only the observable names and signatures. Use this
file for an intake-stage task that does not yet have the full `observable`
mapping in `task.yaml`. Do not add source records, hashes, checker settings, or
limitations to this file. Those facts belong in `task.yaml`, the analysis
records, or `RATIONALE.md`.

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
The pinned source ledger supplies that record.

`RATIONALE.md` uses these exact sections in this order:

1. `Summary`
2. `Why selected`
3. `Criteria`
4. `Records`
5. `Source record`

Use the fixed bold labels in the template. The `Criteria` section contains
`Required behavior`, `Semantic discriminators`, and `Scope and assumptions`.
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

Describe the source-grounded task criteria.

**Semantic discriminators.**

Describe plausible near-miss semantics.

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

`public/` is present only on a handful of tasks. `evaluator/` is present only
on tasks with a recorded `evaluator_validation` result. `analysis/` contains
machine inputs and records that support the human summary in `RATIONALE.md`.

### Common manifest

```yaml
schema_version: "1.0"
task_id: upstream-protocol-family
prompt_version: "1.0"
split: unassigned                 # unassigned | dev | private
domain: distributed               # distributed | concurrent
category: consensus_smr
difficulty: null                  # anchor | medium | hard | expert
source_record:
  source_id: upstream-project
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
    upstream_path: LICENSE
local_files: []
prompt_path: prompt.md            # optional; defaults to prompt.md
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
  semantic_validation: unknown
  evaluator_validation: unknown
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
    upstream_path: specifications/Protocol.tla
    local_path: upstream/specifications/Protocol.tla
    sha256: 0123... # 64 lowercase hexadecimal characters
curator_status: admitted
```

Local artifact paths must stay below `upstream/`. Validation rejects missing
files, hash mismatches, duplicate paths, path traversal, symlink escapes,
undeclared external sources, and incomplete dependency or license ledgers.

Admit a task whose manifest is at `curator_status: inventoried` with:

```console
uv run tlacurator admit-source inventory.yaml \
  --checkout /path/to/upstream-checkout \
  --external-checkout community-modules=/path/to/community-modules-checkout \
  --output /path/to/staging/task-id
```

The command runs all of stage 1. It copies the pinned dependency closure,
configurations, documents, and licenses byte-for-byte. It never repairs,
normalizes, or rewrites protocol semantics. It then runs the bounded execution
and writes `analysis/bounded-execution.yaml` into the package.

The command attests the toolchain before it writes anything, so a missing or
unpinned JAR cannot leave a half-admitted package. It exits with status 2 when
the bounded execution does not pass. The failed result stays recorded as
`diagnostic_passed: false`; it never becomes an absent record.

### Workflow progress

The single monotonic ladder is:

1. `inventoried`
2. `admitted`
3. `prompt_ready`
4. `planned`
5. `draft`
6. `audited`
7. `released`

One command runs all of stage 1. A package therefore moves from `inventoried`
to `admitted` in one step. The `admitted` status records that the import and
the bounded execution both ran. It does not record that they passed. Read the
`bounded_execution` property for that result.

The first three statuses cover stage 1 and the start of stage 2. Once a task
reaches `planned`, it must declare an observable interface and small, medium,
and edge configurations. The last two statuses record the release gate:
`audited` states that the task passed the gate, and `released` states that the
task is published.

`curator_status` records work progress. It does not state that a task is
suitable for an experiment: manifest maturity does not imply suitability for
every experiment. Use the [dataset properties](#2-dataset-properties) to
select tasks for an experiment, and keep incomplete checks as `unknown`.

`prompt_ready` and later statuses require the source-grounded prompt contract.
The prompt must contain the prescribed model, state, interaction, transition,
fault, fairness, property, observable-interface, deliverable, and source-record
sections without embedded TLA+ code.

## 5. Curator workflow

Create a task package as soon as you start work. Record incomplete suitability
checks as `unknown` in `task.yaml`. Do not keep a separate candidate registry.

### Source review

Record the DOI, venue, year, stable artifact URL, exact license, lineage,
assumptions, claimed properties, and degree of public TLA+ exposure. Record
`not_satisfied` when records show a suitability defect. Record `unknown`
when the source lacks sufficient records. Keep the reason in the generated
property observation.

Record the result of each suitability check in the five dataset properties.
Experiments select tasks with direct property filters. The project does not
use one admission score or one qualified state.

### Repeat a recorded bounded execution

`tlacurator admit-source` runs the import step and the execution step
together, so it needs an upstream checkout. To repeat only the execution step
for one package or for the whole corpus, run:

```sh
uv run python scripts/rerun-bounded-execution --only TASK_ID
```

The script verifies every imported file hash again, runs SANY and TLC with the
limits of the committed record, and prints each difference from
`analysis/bounded-execution.yaml`. It writes the new records to a scratch
directory. It never writes into `dataset/`. Use it to test a toolchain change
or a curator code change before you re-import a source.

### Independent construction

1. Expert A creates `dataset/tasks/<task>/task.yaml` and writes the golden spec.
2. Expert B checks every initial state, transition, assumption, and property
   against the primary source.
3. Expert C adjudicates every disagreement.
4. Freeze the golden spec before a different curator writes the prompt.
5. Use the prompt sections Model, State, Communication, Transitions, Faults,
   Fairness, Properties, Observable Interface, and Deliverables.
6. Do not include pseudocode, TLA+ fragments, citations, protocol names, or
   distinctive identifiers in a scored prompt.
7. Add a curator-only `RATIONALE.md`. Use the exact sections `Summary`, `Why
   selected`, `Criteria`, `Records`, and `Source record`. Use the fixed bold
   labels from the template. Explain what the task models. Explain what
   capability it adds to the dataset. Describe the source-grounded criteria,
   near-miss semantics, finite scope, and abstraction assumptions. Record the
   source and license basis. Run `uv run tlacurator sync` to create
   the generated records text. Do not edit generated text between its
   markers. The file is required by package validation. The runner never
   copies it into the agent workspace.

### Abstraction soundness audit

A finite golden spec may omit implementation detail, but it must not silently
change which histories are legal. Before you freeze a golden spec, record the
linearization point or temporal interpretation of every operation result and
every abstract-history update. Then exercise overlapping operations where a
physical reservation precedes a delayed data access, another operation
overtakes it, and one participant stops. Check both the physical state and the
abstract history at every return action.

In particular:

- do not equate occupied physical cells with logical queue contents unless the
  source proves that relationship under pending reservations;
- represent committed-but-not-yet-returned operations explicitly when they can
  justify a later empty or failure result;
- do not update an abstract FIFO only at a convenient physical action if the
  source permits a different linearization ordering;
- do not collapse several hazard, era, epoch, or reference-count slots into
  one scalar reservation when a thread may retain several protected objects;
- preserve source-distinct parent, target, helper, and handoff reservations
  whenever reclamation scans observe them separately; and
- treat environment admission guards, such as bounded capacity or a finite
  allocator, as explicit scope assumptions rather than protocol transitions.

For each such abstraction, retain at least one positive overlapping trace and
one near-miss negative trace. If the source proof relies on completing a
pending invocation in a history extension, the golden spec must carry enough
observable or hidden history to validate that completion; a cardinality-only
invariant is not sufficient to validate the completion.

### Evaluator records

Set `evaluator_validation` to `satisfied` only when a task has three validated
finite configurations, at least 20 positive traces, at least 20 negative
traces, at least 12 retained non-equivalent mutants, and machine-generated
records that each retained mutant is distinguished. A liveness task also
needs at least four fairness or lasso cases.

Every liveness task must also test the candidate-authored `Spec` directly.
An evaluator-defined `FairSpec` is useful for controlled positive and negative
lassos, but it does not prove that the submission declared the required
fairness. Add hidden checks with `SPECIFICATION Spec` for both the required
progress property and a `HiddenRequiredFairness` formula built from the
candidate's exposed actions. Retain an omitted-fairness mutant that fails this
candidate-level check. When weak rather than strong fairness is semantically
required, add a bounded behavior admitted by weak fairness but excluded by
blanket strong fairness; if no such discriminator finishes within task limits,
record that evaluator gap instead of claiming exact fairness equivalence.

Use reachability checks for positive witnesses: define a hidden predicate that
recognizes completion and ask TLC to disprove its negation. Use invariants or
temporal properties for negative witnesses. Full trace constraints should use a
hidden monitor module and existentially ignore candidate auxiliary state.

Hidden modules may reference only constants, variables, actions, and required
operators in the observable API, standard or supplied modules, and operators
they define themselves. They must not rely on convenient golden spec helpers such
as a private variable tuple, threshold alias, or role-set alias. Audit that
boundary against a generated minimal candidate before collecting records:

```sh
uv run tlacurator audit-evaluator-api TASK
```

After authoring `evaluator/traces.yaml`, audit every witness against the frozen
golden spec and write cryptographic result records back into the corpus:

```sh
# TODO(curator): confirm audit-traces writes into the merged evaluator/audit.yaml
# `traces:` key before relying on this command as written.
uv run tlacurator audit-traces TASK GOLDEN \
  --output TASK/evaluator/audit.yaml
```

The default is one TLC process at a time. Do not raise `--jobs` on a host where
independent TLC processes contend for local liveness/RMI resources.

Use the analysis tools before you use the scorer. Run each concrete mutated
submission in an isolated development environment. Save its result as
`RESULTS/MUTANT_ID.json`. Then freeze the retained set:

```sh
# TODO(curator): confirm record-mutant-audit writes into the merged evaluator/audit.yaml
# `mutants:` key before relying on this command as written.
uv run tlacurator record-mutant-audit TASK RESULTS \
  --output TASK/evaluator/audit.yaml
uv run tlabench validate-task TASK --private
```

The scorer always requires complete evaluator records. It cannot change the
task package or the dataset metadata. Validation requires all trace digests
and all mutant failure records.

### Release gate

The release gate closes stage 2. It adds no artifact. Each check confirms that
the task is already complete.

Run the golden submission through all gates, then test stutter-only,
accept-everything, omitted-fault, incorrect-threshold, stale-epoch, and
action-splitting mutants as applicable. A failed golden run is a dataset defect,
not a model failure. Correct the defect in stage 2, then run the gate again.
Record the resolution before you retry.

Normalize identifiers, remove names and citations, and compare prompt n-grams
against paper text, artifact documentation, and public TLA+ corpora. A curator
does this comparison by hand. No command does it today. Human review remains
necessary because a low lexical match does not prove semantic decontamination.

Use `curator_status` only to track work and control publication. Use the
dataset properties to select tasks for an experiment.

The gate does not measure whether the prompt alone determines the golden spec.
The source-to-sentence mapping shows that the prompt comes from upstream prose.
Benchmark results show prompt sufficiency after release: if no submission ever
passes a task, examine the prompt before you call the task hard.

## Update the diagram

Edit `docs/assets/dataset.dot`. Then run:

```sh
dot -Tsvg docs/assets/dataset.dot -o docs/assets/dataset.svg
dot -Tpng -Gdpi=150 docs/assets/dataset.dot -o docs/assets/dataset.png
```
