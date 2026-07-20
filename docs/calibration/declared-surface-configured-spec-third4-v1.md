# Configured-SPECIFICATION semantic probe: third four

Date: 2026-07-20

The four tasks preceding the Percolator configuration boundary produced two
bidirectional passes and two timeouts:

| Task | Classification | Generated / distinct / depth per direction |
|---|---|---|
| `multiple-consumer-single-producer-queue` | pass | 394,311 / 78,347 / 49 |
| `hazmat-secret-store-recovery` | pass | 89,028 / 17,002 / 29 |
| `ccf-consistency-generic` | timeout | exceeded 60 s |
| `lock-based-linked-list-queue` | timeout | exceeded 60 s |

The two passes are eligible for deterministic promotion. Timeouts establish
neither equality nor inequality. There are no infrastructure errors or
semantic mismatches, and every record retains `official_pass: null`.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 4 \
  --exclude-report registry/declared-surface-configured-spec-first10-v1.json \
  --exclude-report registry/declared-surface-configured-spec-second5-v1.json \
  --exclude-report registry/declared-surface-configured-spec-btree-unbound-v1.json \
  --audited-configured-spec-alias-retry \
  --audited-config-binding-retry \
  --probe-version declared-surface-configured-spec-third4-v1 \
  --output registry/declared-surface-configured-spec-third4-v1.json
```
