# Ringmaster exported-operator binding retry

Date: 2026-07-20

## Scope and result

This diagnostic reruns only `ringmaster-checkpoint-coordination` after adding
source-audited instance substitutions for the imported configuration's
`LogIndex <- MCLogIndex` and `Nat <- MCNat` bindings. The evaluator records the
exact source definitions and applies the substitutions independently to the
oracle and header-renamed candidate instances.

Both wrappers now parse and enter substantial, identical exploration. Each
direction generated 801,101 states and found 69,806 distinct states before
the pinned upstream model raised the same TLC expression-evaluation error.
TLC exited with code 75 after roughly eight seconds, with 41,152 states still
queued. The result is therefore `infrastructure_error`, not a semantic
mismatch or pass.

This report confirms that the wrapper/config binding defect is repaired. It
also shows that the selected upstream finite scope has a later model-runtime
failure that must be resolved from upstream evidence before promotion. The
record retains `official_pass: null` and does not assess an agent submission
or the complete mandatory gate suite.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --frozen-input registry/declared-surface-sany-export-binding-retry-v2.json \
  --frozen-task-id ringmaster-checkpoint-coordination \
  --audited-config-binding-retry \
  --probe-count 1 \
  --probe-version declared-surface-ringmaster-operator-binding-retry-v1 \
  --output registry/declared-surface-ringmaster-operator-binding-retry-v1.json

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-ringmaster-operator-binding-retry-v1.json \
  --check
```
