<!--
Thanks for contributing. Please read CONTRIBUTING.md before filling this in,
especially the "Architecture-level changes" section.
-->

## Summary

<!-- What does this PR change, and why? -->

## Type of change

- [ ] Task package (new/updated `breadth-tasks/<task>/...`)
- [ ] Curation / import / registry tooling (`scripts/`, `src/tla_agent_bench/curation.py`, etc.)
- [ ] Evaluator / sandbox (`docker/`, evaluator runners, TLC/SANY integration)
- [ ] Scoring / calibration / task-state
- [ ] Docs only
- [ ] Other (describe below)

## Architecture-level change

Does this PR change a trust boundary, a module boundary, a task-state axis,
the calibration gate, the CLI surface, or a generated registry's schema?
See `docs/ARCHITECTURE.md` and `CONTRIBUTING.md#architecture-level-changes`
for what counts.

- [ ] **No** — this is a local change (task package, bug fix, test, doc).
- [ ] **Yes** — describe and justify below. *Do not leave this section empty if you checked Yes.*

<!--
If Yes, answer:
1. Which block(s) or boundary does this change? (e.g. "adds a new producer
   into the calibration registry", "widens what the agent sandbox can read")
2. What alternative, narrower change did you consider, and why didn't it work?
3. What existing invariant (fail-closed validation, lifecycle-axis
   independence, sandbox isolation, ...) does this change touch, and how is
   it preserved?
-->

## Checks run

<!-- List the exact commands you ran, e.g. `uv run pytest tests/test_breadth.py`, `uv run pytest`,
`uv run tlabench validate-breadth-task ...`. Call out any expensive check
(TLC model-checking, calibration, Docker sandbox runs) you intentionally did
not run, and why. -->

## Checklist

- [ ] No invented protocol transitions, invariants, repairs, or finite bounds.
- [ ] `breadth-tasks/<task>/upstream/` (if touched) remains byte-for-byte imported, with pinned revision/hash/license updated through the supported workflow.
- [ ] Generated registries (if their inputs changed) were rebuilt via their documented builder script, not hand-edited.
- [ ] JSON schemas regenerated (`uv run ./scripts/export-schemas`) if Pydantic models changed.
- [ ] No private evaluator paths, hidden module names, credentials, or local machine details leaked into public output.
