# Declared-surface automatic gold probe: final seven eligible roots (v6)

Date: 2026-07-20

## Scope

V6 excludes the exact union of all 50 task IDs frozen in the v1 through v5
reports. Only seven additional tasks satisfy the unchanged source,
header-only rename, declared-surface, `Init`/`Next`, and imported-configuration
eligibility checks, so the report explicitly records a seven-task final batch.
Selection remains deterministic by source byte count and task ID.

Every candidate is the exact imported root with only its outer module name
changed to `Solution`. The batch ran sequentially in
`tla-agent-bench:semantic-current`, with Docker networking disabled, 8 CPUs,
16 GB memory, and 60 seconds per semantic direction. The evaluator uses the
pinned TLA+ Tools 1.7.4 JAR.

## Results

V6 produced one bidirectional pass, one bidirectional timeout, five evaluator
infrastructure errors, and no semantic mismatch.

| Rank | Task | Domain | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---|---|---|---|
| 1 | `dfinity-ii-migration` | distributed | timeout | 60.064 s | 60.071 s |
| 2 | `azure-bufferpool-singleflight-recovery` | concurrent | pass | 41,048 generated / 11,518 distinct / depth 16 / 1.095 s | 41,048 / 11,518 / 16 / 1.130 s |
| 3 | `pingcap-distributed-transaction` | distributed | infrastructure | pre-wrapper operator rejection | pre-wrapper operator rejection |
| 4 | `dfinity-ledger-archive` | distributed | infrastructure | missing imported `Functions` module | missing imported `Functions` module |
| 5 | `authenticated-byzantine-broadcast` | distributed | infrastructure | missing imported `Functions` module | missing imported `Functions` module |
| 6 | `bookkeeper-ledger-recovery` | distributed | infrastructure | pre-wrapper operator rejection | pre-wrapper operator rejection |
| 7 | `dfinity-ckbtc` | distributed | infrastructure | pre-wrapper operator rejection | pre-wrapper operator rejection |

The pre-wrapper cases expose undeclared finite operators from their imported
checker scopes: `c1`, `c2`, `c3`, `k1`, and `k2` for the PingCAP transaction
model; six request/response message tags for BookKeeper; and two process IDs
for ckBTC. The two missing-module cases require completing the pinned
dependency closure before retry. None is counted as a semantic failure.

## Limitations

- A pass establishes finite equality of the complete declared state vector
  for one imported scope; it is not an unbounded proof.
- A timeout establishes neither equality nor inequality.
- This probe does not assess prompt fidelity, liveness, fairness, mutants,
  robustness, or an agent submission.
- Every record preserves `official_pass: null`.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 7 \
  --output registry/declared-surface-gold-probe-smallest7-v6.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v3.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v4.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v5.json \
  --probe-version declared-surface-smallest7-v6 \
  --image tla-agent-bench:semantic-current

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest7-v6.json \
  --check
```
