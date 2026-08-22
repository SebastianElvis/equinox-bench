# SafeAtomic checksum sidecar

## Summary

This task models a two-step persistent update: write a new target, then write
its checksum sidecar. Reads and checksum verification may occur between these
steps or after target or sidecar corruption. Verification snapshots the exact
pair that it checks.

## Why selected

This task exercises crash consistency, write ordering, corruption, and
observation-time reasoning. An agent must distinguish the current persistent
state from the pair observed during an earlier verification. The source
project supplies a complete TLA+ model, an exact finite TLC configuration,
four checked invariants, documentation, and an MIT license. Its behavior are
different from the atomic-visibility task because it models a checksum
sidecar and detection, not temporary-file replacement.

No transition, property, or finite bound was added for this benchmark package.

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

The package copies `SafeAtomicChecksum.tla`, `SafeAtomicChecksum.cfg`, the
formal README, and the license byte-for-byte. Their hashes are recorded in
`hidden-eval-data/manifest.yaml`.

**References.**

- [Pinned repository](https://github.com/deepcausa/safeatomic/tree/4905a74334eb7fd0c93e292866d754047718f010)
- [TLA+ model](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.tla)
- [TLC configuration](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.cfg)
- [Formal-model documentation](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/README.md)
- [MIT license](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/LICENSE)
