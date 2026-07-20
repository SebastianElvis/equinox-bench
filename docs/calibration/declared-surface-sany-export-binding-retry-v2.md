# Transitive export plus config-binding semantic retry

Date: 2026-07-20

## Scope

This diagnostic reruns the four inherited-state tasks frozen as infrastructure
errors in `declared-surface-sany-export-first10-v1`. The evaluator combines
their previously attested SANY export evidence with source-audited constants,
variables, finite helper operators, and nullary overrides from the
manifest-hashed reachable `EXTENDS` closure.

Candidate generation is still an exact outer-module header rename to
`Solution`. Both directions ran sequentially in the rebuilt
`tla-agent-bench:semantic-current` image, with networking disabled and a
60-second cap per direction.

## Results

| Task | Classification | Oracle → candidate | Candidate → oracle |
|---|---|---|---|
| `lamport-bakery-model-checker` | pass | 12,962 / 2,303 / depth 39 | 12,962 / 2,303 / depth 39 |
| `lamport-fast-mutual-exclusion` | timeout | exceeded 60 s | exceeded 60 s |
| `boulangerie-model-checker` | timeout | exceeded 60 s | exceeded 60 s |
| `ringmaster-checkpoint-coordination` | infrastructure | top-level config override not exported by wrapper | same |

The Bakery result is a bidirectional finite identity pass and is eligible for
automatic contract promotion. The two timeouts now parse and explore; neither
establishes semantic equality or inequality. Ringmaster reaches TLC, but its
imported configuration assigns `LogIndex <- MCLogIndex` and `Nat <- MCNat`.
Those names are exported by the upstream root but not by the generated
top-level wrapper, so TLC rejects the configuration before exploration. This
is an evaluator composition gap, not a candidate mismatch.

Every record retains `official_pass: null`. The diagnostic does not assess
prompt fidelity, liveness, fairness, mutants, robustness, or agent output.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --frozen-input registry/declared-surface-sany-export-first10-v1.json \
  --frozen-task-id lamport-bakery-model-checker \
  --frozen-task-id lamport-fast-mutual-exclusion \
  --frozen-task-id boulangerie-model-checker \
  --frozen-task-id ringmaster-checkpoint-coordination \
  --audited-config-binding-retry \
  --probe-count 4 \
  --probe-version declared-surface-sany-export-binding-retry-v2 \
  --output registry/declared-surface-sany-export-binding-retry-v2.json

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-sany-export-binding-retry-v2.json \
  --check
```
