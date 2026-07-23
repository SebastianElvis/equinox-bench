# Final SANY-export candidate probe

Date: 2026-07-20

## Scope and result

After excluding all six textual batches and both prior SANY-export batches,
the complete 64-task high-confidence no-contract pool contains exactly one
additional root whose inherited `Init` and `Next` pass pinned-SANY export
verification: `lock-history-prophecy-refinement`.

The exact header-renamed identity check parses in both directions, but TLC
rejects the initial state because the root's four exported variables are not
all initialized by the selected upstream behavior. Both directions exit with
code 255 and the same `current state is not a legal state` diagnostic. This is
an upstream-root/evaluator projection issue, not a semantic mismatch.

There are no further automatically eligible SANY-export roots under the
current imported-config and high-confidence surface policy. The report
retains `official_pass: null` and does not assess an agent submission.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --sany-operator-export-preflight \
  --operator-export-rank-limit 64 \
  --probe-count 1 \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v3.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v4.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v5.json \
  --exclude-report registry/declared-surface-gold-probe-smallest7-v6.json \
  --exclude-report registry/declared-surface-sany-export-first10-v1.json \
  --exclude-report registry/declared-surface-sany-export-next8-v2.json \
  --probe-version declared-surface-sany-export-final1-v1 \
  --output registry/declared-surface-sany-export-final1-v1.json
```
