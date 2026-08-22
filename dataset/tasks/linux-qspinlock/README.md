# Linux queued spinlock

## Summary

This is the native Linux queued spinlock. It combines a compact global lock
word, an optimistic pending-bit path, and an MCS queue with per-CPU nodes.

## Why selected

The task is a distinct production mutual-exclusion lineage. It requires an
agent to model a fast path, bounded forward-progress repair, interrupt nesting,
queue publication, local spinning, head acquisition, and successor handover.
The exact source config explores three CPUs and checks type safety and mutual
exclusion over more than six million distinct states.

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
| `bounded_behavior_comparison` | `unknown` | the bounded behavior comparison record is stale. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: the bounded behavior comparison record is stale.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source, config, repository README, and GPL-2.0 license were copied
byte-for-byte from commit
`c8aff149b069ec39e1f676166bcd6285b222c227`. The exact config completed with
deadlock checking enabled under TLA+ Tools 1.7.4. No source transition,
property, constant, or checker option was changed.

The source and prompt checks are complete. The `behavior_validation` property
remains `unknown`.

**References.**

- [Pinned TLA+ root](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.tla)
- [Pinned TLC config](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.cfg)
- [Model repository documentation](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/README)
- [Official Linux qspinlock design comments](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/kernel/locking/qspinlock.c)
- [Bounded pending-handover change](https://github.com/torvalds/linux/commit/6512276d97b160d90b53285bd06f7f201459a7e3)
- [Pending-path forward-progress change](https://github.com/torvalds/linux/commit/59fb586b4a07b4e1a0ee577140ab4842ba451acd)
- [Queue-head forward-progress change](https://github.com/torvalds/linux/commit/c61da58d8a9ba9238250a548f00826eaf44af0f7)
