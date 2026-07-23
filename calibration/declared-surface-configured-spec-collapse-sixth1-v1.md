# Configured-spec collapse and scheduler diagnostics

Date: 2026-07-21

Two source-grounded configured-spec probes freeze the next semantic-candidate
boundary:

- `pingcap-collapse-rollbacks` resolves `PercolatorSpec`, `Init`, and `Next`
  from the immutable CollapseRollbacks source, but fails closed before TLC.
  Its imported `Test1.cfg` assigns `c1 = c1`, `c2 = c2`, and `c3 = c3`;
  these root-level finite operators are not admitted by the enabled audited
  mode. The report therefore records an `infrastructure_error`, no semantic
  directions, and the exact config and source hashes needed for a future
  audited binding.
- `ubisoft-task-scheduler` resolves `Spec`, `Init`, and `Next`, passes SANY in
  both directions, and reaches the fixed 60-second TLC limit in both
  candidate-to-oracle and oracle-to-candidate checks. The timeout establishes
  neither semantic equality nor inequality.

Both reports retain `official_pass: null`; they are evaluator diagnostics, not
agent scores. Reproducibility is checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-configured-spec-collapse-alias-v1.json \
  --check
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-configured-spec-sixth1-v1.json \
  --check
```
