# Configured-SPECIFICATION semantic probe: fourth four

Date: 2026-07-20

After quarantining the Percolator and Cosmos finite-operator adapter gaps, the
next four upstream-backed tasks produced one bounded bidirectional pass and
three fixed-limit timeouts:

| Task | Classification | Generated / distinct / depth per direction |
|---|---|---|
| `paxos-commit-protocol` | timeout | exceeded 60 s |
| `lock-history-prophecy-refinement` | pass | 69 / 28 / 10 |
| `cartesi-preemptive-batch-recovery` | timeout | exceeded 60 s |
| `unreliable-failure-detector` | timeout | exceeded 60 s |

The lock-history task is eligible for deterministic promotion. A timeout
establishes neither semantic equality nor inequality; the other three remain
in the slate for bounded-configuration work. Every record retains
`official_pass: null`, so this report is not an agent score.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 4 \
  --exclude-report registry/declared-surface-configured-spec-first10-v1.json \
  --exclude-report registry/declared-surface-configured-spec-second5-v1.json \
  --exclude-report registry/declared-surface-configured-spec-third4-v1.json \
  --exclude-report registry/declared-surface-configured-spec-btree-override-v1.json \
  --exclude-report registry/declared-surface-configured-spec-percolator-alias-v1.json \
  --exclude-report registry/declared-surface-configured-spec-cosmos-alias-v1.json \
  --audited-configured-spec-alias-retry \
  --audited-config-binding-retry \
  --probe-version declared-surface-configured-spec-fourth4-v1 \
  --output registry/declared-surface-configured-spec-fourth4-v1.json
```
