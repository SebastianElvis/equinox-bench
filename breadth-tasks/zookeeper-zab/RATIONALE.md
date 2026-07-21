# Zookeeper Zab

## What it is

This package imports ZooKeeper's Zab atomic broadcast model.

## Why it is chosen

It is chosen because it contributes a production atomic-broadcast protocol from its implementation repository.

## References

- [Immutable upstream executable root](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/Zab.tla)
- [Immutable upstream documentation](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/README.md)
- [Immutable upstream model-checking guide](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/doc.md)
- [Immutable upstream verification statistics](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/verification-statistics.md)
- [ZooKeeper protocol internals](https://zookeeper.apache.org/doc/current/zookeeperInternals.html)
- [Pinned upstream repository](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f)

## Artifact and prompt status

The importer copied the root, its locally resolved TLA+ dependency closure, cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `prompt_ready`. The operational prompt is grounded in the
pinned protocol model and ZooKeeper protocol documentation. Upstream supplies
no `.cfg`, but its guide documents the model values and a complete finite
`Parameters` example, while its statistics report several checked scopes.
