# Broad exact-direct probe: Kraft Pull Raft timeout

Date: 2026-07-21

The source-grounded identity probe for `kraft-pull-raft` resolved the upstream
`KRaft` module's `Init`, `Next`, and complete 13-variable state vector with the
pinned SANY toolchain. Its imported `KRaft.cfg` bindings are tied to the exact
recorded source and configuration hashes, and the candidate differs from the
oracle only by a reversible module-header rename.

Both refinement directions entered TLC and made real state-space progress
before reaching the 60-second diagnostic bound. Candidate-in-oracle generated
at least 75,109 states (26,027 distinct), while oracle-in-candidate generated
at least 71,235 states (24,937 distinct). This is therefore a bounded
state-space timeout rather than a parser, adapter, or empty-execution failure.
Semantic equivalence is unassessed: `semantic_pass` and `official_pass` remain
null, so this diagnostic is not an agent score.

The frozen evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentythird1-v1.json \
  --check
```
