# Linux queued spinlock

## Summary

This is the native Linux queued spinlock. It combines a compact global lock
word, an optimistic pending-bit path, and an MCS queue with per-CPU nodes.

## Why selected

The task is a distinct production mutual-exclusion lineage. It requires an
agent to model a fast path, bounded forward-progress repair, interrupt nesting,
queue publication, local spinning, head acquisition, and successor handover.
The exact upstream config explores three CPUs and checks type safety and mutual
exclusion over more than six million distinct states.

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
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The source, config, repository README, and GPL-2.0 license were copied
byte-for-byte from commit
`c8aff149b069ec39e1f676166bcd6285b222c227`. The exact config completed with
deadlock checking enabled under TLA+ Tools 1.7.4. No source transition,
property, constant, or checker option was changed.

The source and prompt checks are complete. The `semantic_validation` property
remains `unknown`.

**References.**

- [Pinned TLA+ root](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.tla)
- [Pinned TLC config](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.cfg)
- [Model repository documentation](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/README)
- [Official Linux qspinlock design comments](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/kernel/locking/qspinlock.c)
- [Bounded pending-handover change](https://github.com/torvalds/linux/commit/6512276d97b160d90b53285bd06f7f201459a7e3)
- [Pending-path forward-progress change](https://github.com/torvalds/linux/commit/59fb586b4a07b4e1a0ee577140ab4842ba451acd)
- [Queue-head forward-progress change](https://github.com/torvalds/linux/commit/c61da58d8a9ba9238250a548f00826eaf44af0f7)
