# Zookeeper System 3 7

## Summary

This package imports ZooKeeper 3.7's system-level model.

## Why selected

It is chosen because it captures coordination among multiple production protocol components.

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

Package status: `imported`. source supplies no TLC configuration for this root, and no `task-input/prompt.md` is included before a prose-sufficiency audit.

**References.**

- [Immutable source executable root](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/system-spec/zk-3.7/ZkV3_7_0.tla)
- [Immutable source documentation](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/README.md)
- [ZooKeeper protocol internals](https://zookeeper.apache.org/doc/current/zookeeperInternals.html)
- [Pinned source repository](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f)
