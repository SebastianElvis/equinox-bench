# Zookeeper System 3 7

## Summary

This package imports ZooKeeper 3.7's system-level model.

## Why selected

It is chosen because it captures coordination among multiple production protocol components.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the pinned source executed no finite configuration. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | a semantic validation record is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the pinned source executed no finite configuration.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: a semantic validation record is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Source record

The importer copied the root, its locally resolved TLA+ dependency closure, cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `imported`. Upstream supplies no TLC configuration for this root, and no `PROMPT.md` is included before a prose-sufficiency audit.

**References.**

- [Immutable upstream executable root](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/system-spec/zk-3.7/ZkV3_7_0.tla)
- [Immutable upstream documentation](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/README.md)
- [ZooKeeper protocol internals](https://zookeeper.apache.org/doc/current/zookeeperInternals.html)
- [Pinned upstream repository](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f)
