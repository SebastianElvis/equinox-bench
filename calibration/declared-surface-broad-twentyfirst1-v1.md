# Broad exact-direct probe: Pull Raft variant 2 timeout

Date: 2026-07-21

The source-grounded identity probe for `pull-raft-variant-2` resolved the
upstream `Init`, `Next`, and complete 13-variable state vector with pinned
SANY. Its imported `PullRaftVariant2.cfg` bindings are tied to the recorded
source and configuration hashes, and the candidate differs from the oracle
only by a reversible module-header rename.

Both refinement directions entered TLC and made substantial real progress
before reaching the 60-second diagnostic bound. Oracle-in-candidate generated
at least 128,355 states (40,519 distinct), while candidate-in-oracle generated
at least 131,821 states (41,315 distinct). The result therefore records a
bounded state-space timeout, not a parser or adapter failure. Semantic
equivalence is unassessed and both `semantic_pass` and `official_pass` remain
null; this diagnostic is not an agent score.

The frozen evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentyfirst1-v1.json \
  --check
```
