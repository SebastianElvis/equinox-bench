# ubisoft-task-scheduler

## Summary

The scheduler transition system for Ubisoft's production task-scheduler library.

## Why selected

It adds task lifecycle and queue coordination from a production concurrency project rather than a textbook example.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable behavior contract and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the observable interface is missing, so the bounded execution reached no declared action. |
| `task_definition` | `unknown` | the observable interface is missing. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the observable interface is missing, so the bounded execution reached no declared action.
- `task_definition` is `unknown`: the observable interface is missing.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
source license byte-for-byte. `task.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the source module is preserved and validated, but the declared prose does not yet provide a sufficiently complete operational description for an NL-to-TLA+ prompt.

**References.**

- [source executable root](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/TaskScheduler.tla)
- [source documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/README.md)
- [source documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/README.md)
- [Pinned source repository](https://github.com/ubisoft/task-scheduler/tree/77e74e7b3e3c783d9c47955deadf158fcc183f39)
