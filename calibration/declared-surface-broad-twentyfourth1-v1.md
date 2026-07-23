# Broad exact-direct probe: incomplete Raft bound

Date: 2026-07-21

The source-grounded identity probe for `raft-reconfiguration-add-remove`
resolved the pinned `RaftWithReconfigAddRemove` module's `Init`, `Next`, and
complete 17-variable state vector. SANY accepted both refinement wrappers, but
TLC rejected both before state exploration because the pinned upstream
configuration does not assign the declared constant `MaxClusterSize`.

This gap cannot be repaired without inventing task semantics. At upstream
commit [`69ad9d6`](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft),
the only add/remove configuration is
[`RaftWithReconfigAddRemove.cfg`](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/RaftWithReconfigAddRemove.cfg).
It assigns `MinClusterSize` and the other state-space limits, but contains no
assignment for `MaxClusterSize`. The root module declares and uses that
constant, and it neither extends nor instantiates a local wrapper that could
supply a replacement. A similarly named bound in another protocol or another
repository is not evidence for this model's intended finite scope.

The analogous `dfinity-ledger-archive` diagnostic remains fail-closed. Its
pinned [`Ledger.cfg`](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ledger-archive/Ledger.cfg)
contains only `SPECIFICATION Spec`, while the commit tree contains no
`Ledger_TLC.tla` wrapper despite the source comment referring to one. Therefore
there is no immutable source-grounded assignment for `DEFAULT_MEMO` in the
imported artifact either.

Both cases remain infrastructure diagnostics with `semantic_pass: null` and
`official_pass: null`. They cannot be promoted as semantic gold and do not
contribute to an agent score. No generic inherited-constant rule was added:
the available evidence proves only that the assignments are absent, not what
their values should be.

The frozen Raft evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentyfourth1-v1.json \
  --check
```
