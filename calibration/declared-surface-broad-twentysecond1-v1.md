# Broad exact-direct probe: standard Raft timeout

Date: 2026-07-21

The source-grounded identity probe for `standard-raft` resolved the upstream
`Init`, `Next`, and complete 13-variable state vector with pinned SANY. Its
imported `Raft.cfg` bindings are tied to the recorded source and configuration
hashes, and the candidate differs from the oracle only by a reversible
module-header rename.

Both refinement directions entered TLC and made substantial real progress
before reaching the 60-second diagnostic bound. Candidate-in-oracle generated
at least 136,310 states (43,141 distinct), while oracle-in-candidate generated
at least 134,283 states (42,548 distinct). The result therefore records a
bounded state-space timeout, not a parser or adapter failure. Semantic
equivalence is unassessed and both `semantic_pass` and `official_pass` remain
null; this diagnostic is not an agent score.

The frozen evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentysecond1-v1.json \
  --check
```
