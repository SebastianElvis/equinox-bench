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

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The root, dependency, config, two documents, and license are copied
byte-for-byte from commit `ef6222500e4ffa62a7361aed74cd03bd514e0ce4`.
No transition, invariant, constant, scope, constraint, or checker option is
changed. The `behavior_validation` property remains `unknown`.

**References.**

- [Pinned repository](https://github.com/Entrolution/bengal-stm/tree/ef6222500e4ffa62a7361aed74cd03bd514e0ce4)
- [Pinned scheduler root](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.tla)
- [Pinned footprint dependency](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/common/Footprint.tla)
- [Pinned TLC config](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.cfg)
- [source verification report](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/README.md)
- [source architecture document](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/docs/architecture.md)
- [Apache-2.0 license](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/LICENSE)
