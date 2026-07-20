# SANY-export semantic probe: next eight transitive roots

Date: 2026-07-20

## Scope

This batch extends the transitive-root probe through raw source-size rank 21,
excluding every task frozen in the six textual batches and the first
SANY-export batch. Pinned TLA+ Tools 1.7.4 verified that each root exports
`Init` and `Next`; candidates are exact outer-module header renames.

Both semantic directions ran sequentially in
`tla-agent-bench:semantic-current`, with networking disabled and a 60-second
cap per direction.

## Results

| Task | Classification | Diagnostic |
|---|---|---|
| `crash-fault-folklore-broadcast` | timeout | both directions exceeded 60 s during exploration |
| `lamport-clocked-mutual-exclusion` | timeout | both directions exceeded 60 s during exploration |
| `cigarette-smokers-synchronization` | infrastructure | undefined config model value `OffersVal` |
| `distributed-spanning-tree` | infrastructure | undefined config model value `rootVal` |
| `parallel-misra-reachability` | infrastructure | undefined config model value `RootVal` |
| `disruptor-spmc-apalache` | infrastructure | imported config/parser composition failure |
| `one-communication-step-consensus` | infrastructure | undefined config model value `BottomVal` |
| `disruptor-mpmc-apalache` | infrastructure | imported config/parser composition failure |

The two timeouts establish neither equality nor inequality. The other six
records are evaluator/configuration failures, not semantic mismatches; they
are candidates for the explicit source-audited config-binding retry. There
were no passes and no mismatches.

Every record retains `official_pass: null`. The diagnostic does not assess
prompt fidelity, liveness, fairness, mutants, robustness, or agent output.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --sany-operator-export-preflight \
  --operator-export-rank-limit 21 \
  --probe-count 8 \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v3.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v4.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v5.json \
  --exclude-report registry/declared-surface-gold-probe-smallest7-v6.json \
  --exclude-report registry/declared-surface-sany-export-first10-v1.json \
  --probe-version declared-surface-sany-export-next8-v2 \
  --output registry/declared-surface-sany-export-next8-v2.json

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-sany-export-next8-v2.json \
  --check
```
