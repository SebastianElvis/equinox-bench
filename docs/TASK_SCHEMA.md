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

## Common manifest

```yaml
schema_version: "1.0"
task_id: upstream-protocol-family
prompt_version: "1.0"
split: unassigned                 # unassigned | dev | private
domain: distributed               # distributed | concurrent
category: consensus_smr
difficulty: null                  # anchor | medium | hard | expert
provenance:
  source_id: upstream-project
  lineage: independent-protocol-lineage
  license: Apache-2.0
  oracle_kind: artifact
source:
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
prompt_path: prompt.md
constants: {}
observable: null
configurations: []
allowed_modules: []
has_liveness: false
has_fault_model: false
multiphase: false
dataset_properties:
  source_provenance: unknown
  bounded_execution: unknown
  task_definition: unknown
  semantic_validation: unknown
  evaluator_validation: unknown
curator_status: inventoried
rejected: false
rejection_reason: null
notes: ""
```

`category` is a closed, underscored taxonomy and must agree with `domain`.
`split` is always explicit: `unassigned` means the task has not yet been
routed into development or private evaluation.

## Immutable upstream ledger

The `source` record pins a full Git object ID, executable root, checker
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
`provenance.license` must match `source.license.identifier`.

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

## Lifecycle and rejection

The single monotonic ladder is:

1. `inventoried`
2. `imported`
3. `smoke_validated`
4. `prompt_ready`
5. `planned`
6. `draft`
7. `audited`
8. `released`

The first four statuses are intake stages. Once a non-rejected task reaches
`planned`, it must declare an observable interface and small, medium, and edge
configurations. `rejected: true` is an orthogonal terminal flag: it requires a
non-empty `rejection_reason` and freezes the task at the lifecycle rung where
the rejection occurred.

`prompt_ready` and later statuses require the source-grounded prompt contract.
The prompt must contain the prescribed model, state, interaction, transition,
fault, fairness, property, observable-interface, deliverable, and provenance
sections without embedded TLA+ code.

## Dataset properties

Manifest maturity does not imply suitability for every experiment. Each task
declares the five properties in
[`TASK-PROPERTIES.md`](TASK-PROPERTIES.md). The generated
`dataset/metadata.yaml` verifies and collects these declarations.

Use direct property filters to select a task set. Missing or stale evidence
produces `unknown`. The system does not compute one general readiness Boolean.
