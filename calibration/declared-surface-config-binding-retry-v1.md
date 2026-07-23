# Audited config-binding semantic retry

Date: 2026-07-20

## Scope

This diagnostic reruns the exact three unresolved tasks frozen by
`declared-surface-gold-probe-smallest7-v6`. The evaluator admits only
source-grounded model values, constants, and operators from each manifest-hashed
upstream configuration and dependency closure. Candidate generation remains an
exact outer-module header rename to `Solution`.

Both semantic directions ran sequentially in
`tla-agent-bench:semantic-current`, with networking disabled and a 60-second
cap per direction.

## Results

| Task | Classification | Oracle → candidate | Candidate → oracle |
|---|---|---|---|
| `pingcap-distributed-transaction` | timeout | exceeded 60 s after real exploration | exceeded 60 s after real exploration |
| `bookkeeper-ledger-recovery` | timeout | exceeded 60 s after real exploration | exceeded 60 s after real exploration |
| `dfinity-ckbtc` | infrastructure | upstream TLC fingerprint failure | upstream TLC fingerprint failure |

The PingCAP and BookKeeper wrappers parse and begin exhaustive exploration, so
their earlier binding failures are repaired; a timeout establishes neither
semantic equality nor inequality. The ckBTC wrapper also parses, but the pinned
upstream transition system attempts to compare a transaction record with the
non-record value `0`. TLC exits with code 75 after one state in both directions.
That is a source/model runtime defect, not a candidate mismatch.

The report therefore contains two timeouts, one infrastructure error, no pass,
and no mismatch. Every record preserves `official_pass: null`. This diagnostic
does not evaluate prompt fidelity, liveness, mutants, robustness, or agent
output.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --frozen-input registry/declared-surface-gold-probe-smallest7-v6.json \
  --frozen-task-id pingcap-distributed-transaction \
  --frozen-task-id bookkeeper-ledger-recovery \
  --frozen-task-id dfinity-ckbtc \
  --audited-config-binding-retry \
  --probe-count 3 \
  --probe-version declared-surface-config-binding-retry-v1 \
  --output registry/declared-surface-config-binding-retry-v1.json

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-config-binding-retry-v1.json \
  --check
```
