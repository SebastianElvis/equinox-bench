# Linux queued spinlock

## What it is

This is the native Linux queued spinlock. It combines a compact global lock
word, an optimistic pending-bit path, and an MCS queue with per-CPU nodes.

## Why it is chosen

The task is a distinct production mutual-exclusion lineage. It requires an
agent to model a fast path, bounded forward-progress repair, interrupt nesting,
queue publication, local spinning, head acquisition, and successor handover.
The exact upstream config explores three CPUs and checks type safety and mutual
exclusion over more than six million distinct states.

## References

- [Pinned TLA+ root](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.tla)
- [Pinned TLC config](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.cfg)
- [Model repository documentation](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/README)
- [Official Linux qspinlock design comments](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/kernel/locking/qspinlock.c)
- [Bounded pending-handover change](https://github.com/torvalds/linux/commit/6512276d97b160d90b53285bd06f7f201459a7e3)
- [Pending-path forward-progress change](https://github.com/torvalds/linux/commit/59fb586b4a07b4e1a0ee577140ab4842ba451acd)
- [Queue-head forward-progress change](https://github.com/torvalds/linux/commit/c61da58d8a9ba9238250a548f00826eaf44af0f7)

## Source status

The source, config, repository README, and GPL-2.0 license were copied
byte-for-byte from commit
`c8aff149b069ec39e1f676166bcd6285b222c227`. The exact config completed with
deadlock checking enabled under TLA+ Tools 1.7.4. No source transition,
property, constant, or checker option was changed.

The task is source-ready and prompt-ready. Semantic calibration is still a
separate required milestone before the task can enter a scored slate.
