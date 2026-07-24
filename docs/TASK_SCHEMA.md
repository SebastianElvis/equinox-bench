# Unified task-package schema

Every benchmark candidate lives at `dataset/tasks/<task_id>/` and is described by one
`task.yaml` manifest validated by `TaskSpec`. Directory placement no longer
encodes maturity or visibility; the manifest's `split` and `curator_status`
fields do.

Validate any package with:

```console
uv run tlabench validate-task dataset/tasks/<task_id>
```

Use `--private` only when validating the hidden checks, traces, mutants, and
fairness cases of a fully curated package.

## File layout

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
  evaluator/                    # hidden evaluator package (present only when curated)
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

Use these exact sections in this order:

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

Run `uv run tlacurator sync-rationales` after records or property states
change. Do not edit text between the `tlacurator:records` or
`tlacurator:gaps` markers.

`public/` is present only on a handful of tasks. `evaluator/` is present only
on tasks with a recorded `evaluator_validation` result. `analysis/` contains
machine inputs and records that support the human summary in `RATIONALE.md`.
`analysis/` and `evaluator/` back the dataset properties in
[`TASK-PROPERTIES.md`](TASK-PROPERTIES.md).

## Common manifest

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

## Immutable source record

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
curator_status: imported
```

Local artifact paths must stay below `upstream/`. Validation rejects missing
files, hash mismatches, duplicate paths, path traversal, symlink escapes,
undeclared external sources, and incomplete dependency or license ledgers.

Import a task whose manifest is at `curator_status: inventoried` with:

```console
uv run tlacurator import-task-source inventory.yaml \
  --checkout /path/to/upstream-checkout \
  --external-checkout community-modules=/path/to/community-modules-checkout \
  --output /path/to/staging/task-id
```

The importer copies the pinned dependency closure, configurations, documents,
and licenses byte-for-byte. It never repairs, normalizes, or rewrites protocol
semantics.

## Workflow progress

The single monotonic ladder is:

1. `inventoried`
2. `imported`
3. `smoke_validated`
4. `prompt_ready`
5. `planned`
6. `draft`
7. `audited`
8. `released`

The first four statuses are intake stages. Once a task reaches `planned`, it
must declare an observable interface and small, medium, and edge
configurations.

`curator_status` records work progress. It does not state that a task is
suitable for an experiment. Record defects with `not_satisfied` properties.
Keep incomplete checks as `unknown`.

`prompt_ready` and later statuses require the source-grounded prompt contract.
The prompt must contain the prescribed model, state, interaction, transition,
fault, fairness, property, observable-interface, deliverable, and source-record
sections without embedded TLA+ code.

## Dataset properties

Manifest maturity does not imply suitability for every experiment. Each task
declares the five properties in
[`TASK-PROPERTIES.md`](TASK-PROPERTIES.md). The generated
`dataset/metadata.yaml` verifies and collects these declarations.

Use direct property filters to select a task set. Missing or stale records
produces `unknown`. The system does not compute one general readiness Boolean.
