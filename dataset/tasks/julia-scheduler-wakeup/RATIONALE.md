# julia-scheduler-wakeup

## Summary

This is Julia's executable TLA+ model of its task-scheduler sleep and wake
handshake. The concrete instance has three workers in two pools. It checks that
waking one sleeping worker after an insert does not lose queued work.

## Why selected

The task comes from a large production concurrency project. It covers a subtle
race between queue insertion, sleep publication, a second queue check, the
running-worker count, and parking. The upstream project supplies a finite
instance, a TLC configuration, a safety invariant, a deadlock check, and a
detailed natural-language explanation. This makes the task ready for bounded
evaluation without inventing a transition system or checker setup.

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
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The repository importer copied the executable root, its dependency, the
checker configuration, the documentation, and the license byte-for-byte. The
manifest records the upstream path and SHA-256 digest of each copied file. The
prompt only paraphrases the pinned source and preserves its exact public names.

**References.**

- [Pinned upstream repository](https://github.com/JuliaLang/julia/tree/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1)
- [Executable concrete model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.tla)
- [Scheduler wake model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/SchedulerWake.tla)
- [TLC configuration](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.cfg)
- [Scheduler wakeup documentation](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup.md)
- [MIT license](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/LICENSE.md)
