# Configured-spec ledger diagnostics

Date: 2026-07-21

Two source-grounded identity probes freeze the next configured-spec candidate
boundary:

- `dfinity-ledger-archive` resolves the upstream `Spec`, `Init`, and `Next`, and
  SANY succeeds in both inclusion directions. TLC then rejects both wrappers
  because the immutable `Ledger.cfg` does not assign `DEFAULT_MEMO`. This is an
  evaluator/configuration infrastructure error, not evidence for or against
  semantic equivalence.
- `bookkeeper-ledger-recovery` resolves the upstream `Spec`, `Init`, and `Next`
  and passes SANY in both directions. Both TLC searches reach the fixed
  60-second limit after generating initial and successor states. The timeouts
  establish neither semantic equality nor inequality.

Both diagnostic reports retain `official_pass: null`; neither contributes an
agent score or a semantic-gold promotion. Their frozen inputs can be checked
without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-configured-spec-seventh1-v1.json \
  --check
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-configured-spec-eighth1-v1.json \
  --check
```
