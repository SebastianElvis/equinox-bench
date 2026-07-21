# Bengal STM footprint-aware scheduler

## What it is

This task models a software-transaction scheduler with declared and actual
read/write footprints, dependency graphs, execution admission, incarnation
tracking, dirty resubmission, completion cascades, and retry park/wake logic.

## Why it is chosen

This is a production concurrent-transactions protocol with several interacting
subprotocols and explicit bug history. It tests whether an agent can preserve
fine-grained shared-object steps, semaphore boundaries, dependency direction,
fresh incarnation state, exactly-once cascades, footprint coverage, and the
ordering that prevents a lost wakeup.

The exact config checks nine meaningful invariants and deadlock freedom. It
exhausts 1,900,552 distinct states, so this is also a strong high-complexity
task for early difficulty calibration.

## References

- [Pinned repository](https://github.com/Entrolution/bengal-stm/tree/ef6222500e4ffa62a7361aed74cd03bd514e0ce4)
- [Pinned scheduler root](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.tla)
- [Pinned footprint dependency](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/common/Footprint.tla)
- [Pinned TLC config](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.cfg)
- [Upstream verification report](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/README.md)
- [Upstream architecture document](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/docs/architecture.md)
- [Apache-2.0 license](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/LICENSE)

## Source status

The root, dependency, config, two documents, and license are copied
byte-for-byte from commit `ef6222500e4ffa62a7361aed74cd03bd514e0ce4`.
No transition, invariant, constant, scope, constraint, or checker option is
changed. Semantic calibration is still required before official scoring.
