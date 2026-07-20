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
category: consensus
source:
  repository: https://github.com/owner/repository
  commit: 0123456789abcdef0123456789abcdef01234567
  root: specifications/Protocol.tla
  configs:
    - specifications/Protocol.cfg   # may be [] when upstream supplies no CFG
  documents:
    - specifications/README.md      # at least one source for the NL prompt
  module_search_paths: []           # ordered upstream -I directories, if needed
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

After import, every copied file has a byte-level record:

```yaml
local_files:
  - role: root                      # root | dependency | config | document | license
    upstream_path: specifications/Protocol.tla
    local_path: upstream/specifications/Protocol.tla
    sha256: 0123...                 # 64 lowercase hexadecimal characters
status: imported
```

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
  --output /path/to/staging/task-id
```

The importer discovers local modules referenced by `EXTENDS` and `INSTANCE`,
copies the closure plus declared configs/docs/license with `shutil.copyfile`,
and writes hashes. It refuses a mismatched commit, ambiguous dependency,
missing declared file, or pre-existing output directory. It performs no TLA+
generation, normalization, namespace rewriting, or semantic repair.

The dependency scanner is intentionally conservative. Imports that use custom
module search paths or generated modules must be staged by a source-specific
adapter and still satisfy the same byte-for-byte manifest.
