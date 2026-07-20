# Percolator transaction protocol

This artifact is PingCAP's formal model of the Percolator transaction protocol used by TiKV. It was chosen as a widely deployed optimistic transaction lineage with locks, timestamps, and commit phases.

- Upstream root: [Percolator.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/Percolator/Percolator.tla)
- Upstream notes: [README](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/Percolator/README.md)
- Immutable source revision: [8ae629d](https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d)

The package remains `imported`: the checked-in README describes execution, not enough transition detail for reconstruction.
