# First broad-SANY surface diagnostics

Date: 2026-07-21

## Scope and result

This milestone opts into every parser-supported, imported-config surface that
has no semantic contract, while retaining the source-grounded pinned-SANY
`Init`/`Next` export preflight. It freezes the first three newly selected
diagnostics; none is an official benchmark or agent score.

- `snapshot-isolation-key-value-store` passes SANY in both identity-check
  directions. Each TLC exploration runs for at least 60 seconds and times out,
  so semantic equivalence remains unassessed.
- `spanning-algorithm-checker` reaches an exact infrastructure error before
  exploration: the finite scope contains undeclared root-level overrides
  `NoPrnt`, `Proc`, and `root`.
- `readers-writers-lock` passes the operator-export preflight, but both wrapper
  instances fail semantic analysis because the inherited `NumActors` constant
  has no substitution. The identity probe therefore has verdicts `None, None`.

All three reports retain `official_pass: null`. Timeout and infrastructure
diagnostics are not eligible for semantic-gold promotion.

## Reproduction

The reports embed the exact ordered exclusion ledger, input hashes, execution
flags, and selected task. Validate each frozen artifact without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-first1-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-spanning-unbound-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-readers-unbound-v1.json --check
```
