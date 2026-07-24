# Bengal STM footprint-aware scheduler

## Summary

This task models a software-transaction scheduler with declared and actual
read/write footprints, dependency graphs, execution admission, incarnation
tracking, dirty resubmission, completion cascades, and retry park/wake logic.

## Why selected

This is a production concurrent-transactions protocol with several interacting
subprotocols and explicit bug history. It tests whether an agent can preserve
fine-grained shared-object steps, semaphore boundaries, dependency direction,
fresh incarnation state, exactly-once cascades, footprint coverage, and the
ordering that prevents a lost wakeup.

The exact config checks nine meaningful invariants and deadlock freedom. It
exhausts 1,900,552 distinct states, so this is also a strong high-complexity
task for early difficulty evaluation.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The root, dependency, config, two documents, and license are copied
byte-for-byte from commit `ef6222500e4ffa62a7361aed74cd03bd514e0ce4`.
No transition, invariant, constant, scope, constraint, or checker option is
changed. The `semantic_validation` property remains `unknown`.

**References.**

- [Pinned repository](https://github.com/Entrolution/bengal-stm/tree/ef6222500e4ffa62a7361aed74cd03bd514e0ce4)
- [Pinned scheduler root](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.tla)
- [Pinned footprint dependency](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/common/Footprint.tla)
- [Pinned TLC config](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.cfg)
- [Upstream verification report](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/README.md)
- [Upstream architecture document](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/docs/architecture.md)
- [Apache-2.0 license](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/LICENSE)
