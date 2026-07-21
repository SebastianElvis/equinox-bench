# Distributed transaction

This artifact models PingCAP's distributed transaction workflow across several upstream model-checking scenarios. It was chosen for its multi-phase transaction semantics and multiple checked configurations.

- Upstream root: [DistributedTransaction.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/DistributedTransaction.tla)
- Upstream notes: [README](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/README.md)
- Upstream finite model wrapper: [Test1.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/Test1.tla)
- Upstream reduced finite model wrapper: [Test3.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/Test3.tla)
- Immutable source revision: [8ae629d](https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d)

The package is `prompt_ready`: its operational reconstruction is grounded in
the pinned executable model and project notes. Hidden semantic tests are not
yet attached.
