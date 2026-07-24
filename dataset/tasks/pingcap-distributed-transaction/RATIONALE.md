# Distributed transaction

This artifact models PingCAP's distributed transaction workflow across several upstream model-checking scenarios. It was chosen for its multi-phase transaction semantics and multiple checked configurations.

- Upstream root: [DistributedTransaction.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/DistributedTransaction.tla)
- Upstream notes: [README](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/README.md)
- Upstream finite model wrapper: [Test1.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/Test1.tla)
- Upstream reduced finite model wrapper: [Test3.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/Test3.tla)
- Immutable source revision: [8ae629d](https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d)

The bounded semantic contract uses the pinned `Test3` profile because it keeps
two keys and both optimistic and pessimistic transaction modes while reducing
the client set from three to two. Exact bidirectional identity checking
exhausted this profile with 17,691 generated states, 1,722 distinct states, and
depth 22. The hidden semantic sidecar is therefore attached; the larger
upstream `Test1` profile remains a runtime stress configuration.
