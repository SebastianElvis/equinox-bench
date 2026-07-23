# Toolbox SPECIFICATION resolution and audited timeout retry

Date: 2026-07-21

This milestone freezes exact identity probes for two upstream Toolbox-style
models whose configured behavior operators required source-grounded resolution:

- `pingcap-resolved-ts`: configured `RTSpec`, decomposed to the exported
  `RTInit` and `RTNext` operators;
- `dijkstra-mutex-four-processors`: configured `Spec`, decomposed to `Init` and
  `Next` in the root module.

The 60-second report records clean SANY processing and TLC timeouts in both
refinement directions for both tasks. The second report is the sole audited
retry of those exact frozen inputs at the 120-second cap. It ran under the
repository-wide exclusive semantic-probe host lock, so its resource observation
is serialized and authoritative.

All four 120-second directions timed out. PingCAP ResolvedTS reached more than
6.1 million distinct states with over 4.2 million queued; Dijkstra mutex reached
more than 3.47 million distinct states with over 768,000 queued. These results
establish bounded state-space cost only. A timeout is not a semantic verdict,
`semantic_pass` and `official_pass` remain null, and neither task is promoted.

Frozen report SHA-256 digests:

- 60 seconds: `857fe1e13e79186aba272f7d9a08dd8e138ad68742932c31c7a246b7d1dbb52f`
- 120 seconds: `f1277ec801df60134e06d6ddd02cbbe8de89841235deeb1ef0c12299e6d37c2c`

Both reports can be validated without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-toolbox-spec-resolved-two-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-toolbox-spec-resolved-timeout120-v1.json \
  --check
```

