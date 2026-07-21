# SafeAtomic checksum sidecar

## What it is

This task models a two-step persistent update: write a new target, then write
its checksum sidecar. Reads and checksum verification may occur between these
steps or after target or sidecar corruption. Verification snapshots the exact
pair that it checks.

## Why it is chosen

This task exercises crash consistency, write ordering, corruption, and
observation-time reasoning. An agent must distinguish the current persistent
state from the pair observed during an earlier verification. The upstream
project supplies a complete TLA+ model, an exact finite TLC configuration,
four checked invariants, documentation, and an MIT license. Its semantics are
different from the atomic-visibility task because it models a checksum
sidecar and detection, not temporary-file replacement.

No transition, property, or finite bound was added for this benchmark package.

## References

- [Pinned repository](https://github.com/deepcausa/safeatomic/tree/4905a74334eb7fd0c93e292866d754047718f010)
- [TLA+ model](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.tla)
- [TLC configuration](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.cfg)
- [Formal-model documentation](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/README.md)
- [MIT license](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/LICENSE)

## Imported files

The package copies `SafeAtomicChecksum.tla`, `SafeAtomicChecksum.cfg`, the
formal README, and the license byte-for-byte. Their hashes are recorded in
`breadth-task.yaml`.
