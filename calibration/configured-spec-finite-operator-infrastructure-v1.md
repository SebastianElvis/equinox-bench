# Configured-spec finite-operator infrastructure probes

Date: 2026-07-21

These source-grounded configured-spec probes isolate two tasks before the next
semantic batch. In both cases the evaluator recovered the configured
specification and its nullary `Init` and `Next` operators, then failed closed
before TLC execution because the imported configuration contains root-level
finite operator assignments that have not been admitted by an audited binding
mode.

| Task | Configured specification | Blocking finite operators |
|---|---|---|
| `pingcap-percolator` | `PercolatorSpec` in `upstream/Percolator/Test1.cfg` | `c1`, `c2`, `c3` |
| `cosmos-anomalies` | `Spec` in `upstream/simple-model/AnomaliesCosmosDB.cfg` | `Checkpoints`, `Epochs`, `LogIndices` |

Each record is therefore classified `infrastructure_error`, has no executed
semantic directions, and retains `official_pass: null`. These are evaluator
coverage findings, not protocol mismatches or agent scores. A retry requires a
separate source-audited finite-operator binding; the probe does not relax the
existing policy.

The Percolator report is reproduced with:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 1 \
  --exclude-report registry/declared-surface-configured-spec-first10-v1.json \
  --exclude-report registry/declared-surface-configured-spec-second5-v1.json \
  --exclude-report registry/declared-surface-configured-spec-third4-v1.json \
  --exclude-report registry/declared-surface-configured-spec-btree-override-v1.json \
  --audited-configured-spec-alias-retry \
  --probe-version declared-surface-configured-spec-percolator-alias-v1 \
  --output registry/declared-surface-configured-spec-percolator-alias-v1.json
```

The Cosmos report adds the Percolator report to the exclusion set and uses
`declared-surface-configured-spec-cosmos-alias-v1` as its probe version and
output name. Passing `--check` to either frozen command verifies byte-for-byte
reproducibility without rewriting the report.
