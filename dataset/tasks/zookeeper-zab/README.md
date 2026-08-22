# Zookeeper Zab

## Summary

This package imports ZooKeeper's Zab atomic broadcast model.

## Why selected

It is chosen because it contributes a production atomic-broadcast protocol from its implementation repository.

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

The source importer copied the root, its locally resolved TLA+ dependency closure, cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `prompt_ready`. The operational prompt is grounded in the
pinned protocol model and ZooKeeper protocol documentation. source supplies
no `.cfg`, but its guide documents the model values and a complete finite
`Parameters` example, while its statistics report several checked scopes.

**References.**

- [Immutable source executable root](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/Zab.tla)
- [Immutable source documentation](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/README.md)
- [Immutable source specification-checking guide](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/doc.md)
- [Immutable source verification statistics](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/verification-statistics.md)
- [ZooKeeper protocol internals](https://zookeeper.apache.org/doc/current/zookeeperInternals.html)
- [Pinned source repository](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f)
