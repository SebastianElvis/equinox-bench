# Breadth-task intake schema

The breadth pass fills the 150-task candidate pool from executable upstream
TLA+ artifacts before investing in hidden semantic tests. It never authors or
repairs a protocol transition system.

Each candidate is represented by a `breadth-task.yaml` file validated with:

```console
tlabench validate-breadth-task path/to/breadth-task.yaml
```

## Schema

```yaml
schema_version: "1.0"
task_id: upstream-protocol-family
domain: distributed                 # distributed | concurrent
category: consensus_smr
source:
  repository: https://github.com/owner/repository
  commit: 0123456789abcdef0123456789abcdef01234567
  root: specifications/Protocol.tla
  configs:
    - specifications/Protocol.cfg   # may be [] when upstream supplies no CFG
  documents:
    - specifications/README.md      # at least one source for the NL prompt
  module_search_paths: []           # ordered upstream -I directories, if needed
  tlc:                              # omit to keep TLC's default deadlock check
    check_deadlocks: false
    evidence:                       # exact line in a pinned upstream document
      path: specifications/README.md
      line_start: 7
      line_end: 7
  external_sources:                 # optional separately pinned module libraries
    - source_id: community-modules
      repository: https://github.com/tlaplus/CommunityModules
      commit: c2f2c77b1a399e56875d52afd92f4ffd1acb43f2
      modules:                      # exact, complete transitive module set
        - modules/FiniteSetsExt.tla
        - modules/Folds.tla
        - modules/Functions.tla
      license:
        identifier: MIT
        url: https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE
        upstream_path: LICENSE
  license:
    identifier: Apache-2.0
    url: https://github.com/owner/repository/blob/0123456789abcdef0123456789abcdef01234567/LICENSE
    upstream_path: LICENSE
local_files: []                     # populated by the importer
prompt_path: prompt.md
status: inventoried
notes: ""
```

The source commit is an immutable full Git object ID. `root`, `configs`,
`documents`, and the license path are exact paths at that commit. A task with
no upstream CFG records `configs: []` explicitly; it may enter the candidate
inventory but cannot become an executable eval task until its checker setup is
resolved without changing the transition relation.

TLC checks deadlocks by default. A task may disable this check only when its
pinned upstream documentation says to do so. The manifest records the exact
document and line range under `source.tlc.evidence`. The evidence path must be
listed in `source.documents`, and the imported file and line range must exist.
The runner then passes TLC's `-deadlock` flag. This changes only the checker
setting. It does not edit the TLA+ module or configuration file. If `source.tlc`
is absent, the default deadlock check stays enabled.

After import, every copied file has a byte-level record:

```yaml
local_files:
  - source_id: primary              # primary or an external source_id
    role: root                      # also external_dependency | external_license
    upstream_path: specifications/Protocol.tla
    local_path: upstream/specifications/Protocol.tla
    sha256: 0123...                 # 64 lowercase hexadecimal characters
status: imported
```

`category` is fail-closed: it must be one of the twelve predeclared quota keys
in `scripts/build_breadth_selection.py`. Aliases and ad hoc categories are
rejected. The five distributed keys are `consensus_smr`,
`byzantine_agreement_broadcast`,
`election_membership_clocks_snapshots_termination`,
`transactions_storage_replication_consistency`, and
`reconfiguration_topology_coordination`. The seven concurrent keys are
`mutual_exclusion_locks`, `concurrent_data_structures`,
`scheduling_work_stealing_barriers`, `memory_reclamation`,
`persistent_recoverable_concurrency`, `weak_memory`, and
`concurrent_transactions_misc`. The declared domain must agree with the
category.

Local artifact paths must live below `upstream/`. The validator rejects missing
files, hash mismatches, duplicate paths, path traversal, and symlink escapes.
`prompt_ready` and `eval_ready` additionally require `prompt_path` to exist.

Statuses are monotonic workflow labels:

1. `inventoried`: immutable source identity and documentation recorded.
2. `imported`: upstream root, dependency closure, configs, docs, and license
   copied byte-for-byte and hashed.
3. `smoke_validated`: upstream checker invocation succeeds.
4. `prompt_ready`: the NL prompt exists and is independently source-grounded.
5. `eval_ready`: package has passed all breadth-pilot admission checks.
6. `rejected`: retained for deduplication and audit history.

## Verbatim importer

Given an inventory manifest and a checkout at the exact declared commit:

```console
tlabench import-breadth-task inventory.yaml \
  --checkout /path/to/upstream-checkout \
  --external-checkout community-modules=/path/to/community-modules-checkout \
  --output /path/to/staging/task-id
```

The importer discovers local modules referenced by `EXTENDS` and `INSTANCE`,
copies the closure plus declared configs/docs/licenses with `shutil.copyfile`,
and writes hashes. Every external repository has its own full commit ID,
license, exact module allowlist, checkout attestation, `source_id`, and
collision-free local namespace. Transitive external imports must be declared:
the importer never silently searches an unpinned system or user library. It
refuses a mismatched commit, ambiguous dependency, missing declared file, or
pre-existing output directory. It performs no TLA+ generation, normalization,
namespace rewriting, or semantic repair.

The scanner strips nested block comments, line comments, and strings, and only
examines text between a syntactically visible `---- MODULE ... ----` header and
the following `====` terminator. This avoids treating papers or README prose
prepended to a `.tla` file as imports.

For the pinned TLA+ Tools 1.7.4 evaluator, the only skipped modules are the ten
module files actually present in that JAR: `Bags`, `FiniteSets`, `Integers`,
`Naturals`, `Randomization`, `RealTime`, `Reals`, `Sequences`, `TLC`, and
`Toolbox`. `Functions`, `Json`, `TLCExt`, and all CommunityModules `*Ext`
modules are not classified as standard. Their source must be copied and hashed.

The official CommunityModules source pin used by the breadth intake is recorded
in [`registry/import-sources/tlaplus-community-modules.yaml`](../registry/import-sources/tlaplus-community-modules.yaml).
Some modules have optional Java overrides. Copying their TLA+ definitions is
sufficient for source identity and SANY; a task that semantically requires an
override must additionally pin and attest the corresponding library artifact
before it can become `eval_ready`.
