# Configured-SPECIFICATION semantic probe: first ten

Date: 2026-07-20

## Scope

This batch selects the first ten no-contract upstream roots whose imported TLC
configuration names a specification operator that can be decomposed exactly
as `Init /\ [][Next]_vars`. The audit accepts only direct operator identifiers
or one-level qualified operators from a plain named `INSTANCE` without
substitutions. Exact config/source lines, paths, hashes, module closure, and
operator definitions are retained.

The mode composes with audited configuration environments. Candidate API names
remain `Init` and `Next`; only the oracle-side paths are adapted.

## Results

| Task | Classification | Generated / distinct / depth per direction |
|---|---|---|
| `ccf-multi-node-consistency` | pass | 5,442,490 / 1,546,226 / 15 |
| `asyncio-lock-canceled-waiter-bug` | pass | 324 / 116 / 7 |
| `asyncio-lock-canceled-waiter-fix` | pass | 312 / 110 / 7 |
| `aiorwlock-current-production` | pass | 52 / 17 / 5 |
| `asynchronous-termination-abstraction` | timeout | exceeded 60 s |
| `voucher-transaction-lifecycle` | pass | 257 / 64 / 7 |
| `asynchronous-byzantine-agreement` | timeout | exceeded 60 s |
| `poison-pill-blocking-queue` | pass | 5,005,559 / 977,598 / 15 |
| `simplified-fast-paxos` | timeout | exceeded 60 s |
| `disruptor-spmc` | timeout | exceeded 60 s |

Six tasks pass bidirectionally and are eligible for deterministic promotion.
Four timeouts establish neither equality nor inequality. There are no
infrastructure errors or semantic mismatches. Every record retains
`official_pass: null`; this is an identity-control diagnostic, not an agent
score or complete mandatory-gate result.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 10 \
  --audited-configured-spec-alias-retry \
  --audited-config-binding-retry \
  --probe-version declared-surface-configured-spec-first10-v1 \
  --output registry/declared-surface-configured-spec-first10-v1.json
```
