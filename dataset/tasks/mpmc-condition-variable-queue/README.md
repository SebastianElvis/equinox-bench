# mpmc-condition-variable-queue

## Summary

This is a bounded multi-producer, multi-consumer FIFO queue. It models full
and empty blocking through a shared wait set and one-thread notification after
a successful operation.

## Why selected

The model is small, executable, and useful as an anchor task. It requires an
agent to model both queue state and condition-variable style coordination. The
source config checks progress availability and buffer bounds. We add no
transition, property, or finite bound.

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

The source importer copied the root, config, documentation, and license byte for
byte. The prompt is a prose restatement of those pinned files.

**References.**

- [Pinned repository](https://github.com/nikolskiy/learn-tla/tree/d0ae80af8ed900fa3fb10fab35b401383d605e93)
- [Executable model](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/tlaplus/09-mpmc-queue-v2-solution/queue.tla)
- [TLC configuration](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/tlaplus/09-mpmc-queue-v2-solution/queue.cfg)
- [Queue documentation](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/mpmc-queue/README.md)
- [MIT license](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/LICENSE)
