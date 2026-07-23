# Collapsing transaction rollbacks

This artifact models the collapse of rollback records in a distributed transactional store. It was chosen to exercise subtle history-compaction behavior and distinguish the benchmark from consensus-heavy corpora.

- Upstream root: [CollapseRollbacks.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/CollapseRollbacks/CollapseRollbacks.tla)
- Upstream project: [PingCAP TLA+ models](https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d)
- Immutable source revision: [8ae629d](https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d)

The package is `prompt_ready`: its operational reconstruction is grounded in
the pinned executable model and project provenance. Hidden semantic tests are
not yet attached.
