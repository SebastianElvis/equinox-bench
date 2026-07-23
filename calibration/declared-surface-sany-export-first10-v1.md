# SANY-export semantic probe: first ten transitive roots

Date: 2026-07-20

## Scope

This diagnostic batch targets the first ten source-size-ranked tasks rejected
by the conservative textual `Init`/`Next` scanner even though their pinned
roots export those operators through `EXTENDS` or an unnamed top-level
`INSTANCE`. Before Docker execution, pinned TLA+ Tools 1.7.4 parses a generated
query module against the manifest-hashed dependency closure and records the
query, closure hashes, and SANY result.

Candidate generation remains an exact outer-module header rename to
`Solution`. Both semantic directions ran sequentially with networking
disabled, 8 CPUs, 16 GB, and a 60-second cap.

## Results

The batch produced five bidirectional passes, one bidirectional timeout, four
pre-wrapper state-surface infrastructure rejections, and no semantic mismatch.

| Rank | Task | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---|---|---|
| 1 | `lamport-bakery-model-checker` | infrastructure | transitive variables not yet projected | same |
| 2 | `lamport-fast-mutual-exclusion` | infrastructure | transitive variables not yet projected | same |
| 3 | `chang-roberts-ring-election-checker` | pass | 364 / 137 / depth 10 | 364 / 137 / depth 10 |
| 4 | `boulangerie-model-checker` | infrastructure | transitive variables not yet projected | same |
| 5 | `synchronous-termination-apalache-instance` | pass | 3,851 / 129 / depth 1 | 3,851 / 129 / depth 1 |
| 6 | `ewd840-apalache-instance` | pass | 2,303 / 302 / depth 9 | 2,303 / 302 / depth 9 |
| 7 | `yoyo-election-without-pruning` | pass | 170 / 60 / depth 19 | 170 / 60 / depth 19 |
| 8 | `yoyo-election-with-pruning` | pass | 259 / 102 / depth 31 | 259 / 102 / depth 31 |
| 9 | `bosco-byzantine-consensus` | timeout | 60.004 s | 60.034 s |
| 10 | `ringmaster-checkpoint-coordination` | infrastructure | transitive variables not yet projected | same |

State columns are generated / distinct / depth. The four infrastructure
records arise because the roots also inherit their state variables; they are
not semantic failures. The timeout establishes neither equality nor
inequality. Every record preserves `official_pass: null`, and this batch does
not evaluate prompt fidelity, liveness, mutants, robustness, or agent output.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --sany-operator-export-preflight \
  --probe-count 10 \
  --probe-version declared-surface-sany-export-first10-v1 \
  --output registry/declared-surface-sany-export-first10-v1.json

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-sany-export-first10-v1.json \
  --check
```
