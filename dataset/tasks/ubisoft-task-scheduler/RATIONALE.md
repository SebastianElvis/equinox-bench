# ubisoft-task-scheduler

## Summary

The scheduler transition system for Ubisoft's production task-scheduler library.

## Why selected

It adds task lifecycle and queue coordination from a production concurrency project rather than a textbook example.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `task.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the upstream artifact is preserved and validated, but the declared prose does not yet provide a sufficiently complete operational description for an NL-to-TLA+ prompt.

**References.**

- [Upstream executable root](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/TaskScheduler.tla)
- [Upstream documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/README.md)
- [Upstream documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/README.md)
- [Pinned upstream repository](https://github.com/ubisoft/task-scheduler/tree/77e74e7b3e3c783d9c47955deadf158fcc183f39)
