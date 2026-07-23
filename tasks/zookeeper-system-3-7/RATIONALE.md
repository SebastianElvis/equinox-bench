# Zookeeper System 3 7

## What it is

This package imports ZooKeeper 3.7's system-level model.

## Why it is chosen

It is chosen because it captures coordination among multiple production protocol components.

## References

- [Immutable upstream executable root](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/system-spec/zk-3.7/ZkV3_7_0.tla)
- [Immutable upstream documentation](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/README.md)
- [ZooKeeper protocol internals](https://zookeeper.apache.org/doc/current/zookeeperInternals.html)
- [Pinned upstream repository](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f)

## Artifact and prompt status

The importer copied the root, its locally resolved TLA+ dependency closure, cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `imported`. Upstream supplies no TLC configuration for this root, and no `PROMPT.md` is included before a prose-sufficiency audit.
