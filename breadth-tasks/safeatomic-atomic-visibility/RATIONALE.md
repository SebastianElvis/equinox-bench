# SafeAtomic atomic visibility

## What it is

This task models an atomic file replacement. A writer may create a partial
temporary file, finish that file, and replace the target. A reader observes
the target. A crash removes unfinished temporary data without changing the
committed target.

## Why it is chosen

This is a small persistent-concurrency anchor. It tests whether an agent can
separate temporary state from committed state and preserve atomic visibility
across reads and crashes. The upstream project supplies a complete TLA+ model,
an exact finite TLC configuration, three checked invariants, documentation,
and an MIT license. Its semantics are different from the checksum-sidecar
task: this task is about atomic replacement, not integrity verification.

No transition, property, or finite bound was added for this benchmark package.

## References

- [Pinned repository](https://github.com/deepcausa/safeatomic/tree/4905a74334eb7fd0c93e292866d754047718f010)
- [TLA+ model](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.tla)
- [TLC configuration](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.cfg)
- [Formal-model documentation](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/README.md)
- [MIT license](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/LICENSE)

## Imported files

The package copies `SafeAtomicSmoke.tla`, `SafeAtomicSmoke.cfg`, the formal
README, and the license byte-for-byte. Their hashes are recorded in
`breadth-task.yaml`.
