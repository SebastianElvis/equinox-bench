# julia-scheduler-wakeup

## What it is

This is Julia's executable TLA+ model of its task-scheduler sleep and wake
handshake. The concrete instance has three workers in two pools. It checks that
waking one sleeping worker after an insert does not lose queued work.

## Why it is chosen

The task comes from a large production concurrency project. It covers a subtle
race between queue insertion, sleep publication, a second queue check, the
running-worker count, and parking. The upstream project supplies a finite
instance, a TLC configuration, a safety invariant, a deadlock check, and a
detailed natural-language explanation. This makes the task ready for bounded
evaluation without inventing a transition system or checker setup.

## References

- [Pinned upstream repository](https://github.com/JuliaLang/julia/tree/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1)
- [Executable concrete model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.tla)
- [Scheduler wake model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/SchedulerWake.tla)
- [TLC configuration](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.cfg)
- [Scheduler wakeup documentation](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup.md)
- [MIT license](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/LICENSE.md)

## Artifact and prompt derivation

The repository importer copied the executable root, its dependency, the
checker configuration, the documentation, and the license byte-for-byte. The
manifest records the upstream path and SHA-256 digest of each copied file. The
prompt only paraphrases the pinned source and preserves its exact public names.
