# Zookeeper Zab

## Summary

This package imports ZooKeeper's Zab atomic broadcast model.

## Why selected

It is chosen because it contributes a production atomic-broadcast protocol from its implementation repository.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | a bounded source execution is not recorded. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: a bounded source execution is not recorded.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the root, its locally resolved TLA+ dependency closure, cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `prompt_ready`. The operational prompt is grounded in the
pinned protocol model and ZooKeeper protocol documentation. Upstream supplies
no `.cfg`, but its guide documents the model values and a complete finite
`Parameters` example, while its statistics report several checked scopes.

**References.**

- [Immutable upstream executable root](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/Zab.tla)
- [Immutable upstream documentation](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/README.md)
- [Immutable upstream model-checking guide](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/doc.md)
- [Immutable upstream verification statistics](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/verification-statistics.md)
- [ZooKeeper protocol internals](https://zookeeper.apache.org/doc/current/zookeeperInternals.html)
- [Pinned upstream repository](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f)
