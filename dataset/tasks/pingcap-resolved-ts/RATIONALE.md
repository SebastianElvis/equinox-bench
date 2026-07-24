# Resolved timestamp

This artifact models distributed resolved-timestamp advancement. It was chosen for its watermark/progress semantics and dependence on partial knowledge across replicas.

- Upstream root: [MC.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/ResolvedTS/MC.tla)
- Upstream protocol module: [ResolvedTS.tla](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/ResolvedTS/ResolvedTS.tla)
- Immutable source revision: [8ae629d](https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d)

The package is `prompt_ready`: its operational reconstruction is grounded in
the pinned executable model and project provenance. Hidden semantic tests are
not yet attached.
