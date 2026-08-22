# julia-scheduler-wakeup

## Summary

This is Julia's executable TLA+ model of its task-scheduler sleep and wake
handshake. The concrete instance has three workers in two pools. It checks that
waking one sleeping worker after an insert does not lose queued work.

## Why selected

The task comes from a large production concurrency project. It covers a subtle
race between queue insertion, sleep publication, a second queue check, the
running-worker count, and parking. The source project supplies a finite
instance, a TLC configuration, a safety invariant, a deadlock check, and a
detailed natural-language explanation. This makes the task ready for bounded
evaluation without inventing a transition system or checker setup.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The repository importer copied the executable root, its dependency, the
checker configuration, the documentation, and the license byte-for-byte. The
manifest records the source path and SHA-256 digest of each copied file. The
prompt only paraphrases the pinned source and preserves its exact public names.

**References.**

- [Pinned source repository](https://github.com/JuliaLang/julia/tree/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1)
- [Executable concrete model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.tla)
- [Scheduler wake model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/SchedulerWake.tla)
- [TLC configuration](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.cfg)
- [Scheduler wakeup documentation](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup.md)
- [MIT license](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/LICENSE.md)
