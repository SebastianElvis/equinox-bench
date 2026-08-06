<!--
Thanks for contributing. Please read CONTRIBUTING.md before filling this in,
especially the "Architecture-level changes" section.
-->

## Summary

<!-- What does this PR change, and why? -->

## Type of change

- [ ] Task package (new or updated `dataset/tasks/<task>/`)
- [ ] Dataset curator (`src/tla_dataset_curator/`)
- [ ] Evaluator / sandbox (`docker/`, evaluator runners, TLC/SANY integration)
- [ ] Evaluation system / scoring (`src/tla_agent_bench/`)
- [ ] Docs only
- [ ] Other (describe below)

## Architecture-level change

Does this PR change a trust boundary, a package boundary, a task property,
the CLI interface, or the dataset metadata schema?
See `docs/ARCHITECTURE.md` and `CONTRIBUTING.md#architecture-level-changes`
for what counts.

- [ ] **No** — this is a local change (task package, bug fix, test, doc).
- [ ] **Yes** — describe and justify below. *Do not leave this section empty if you checked Yes.*

<!--
If Yes, answer:
1. Which block(s) or boundary does this change? (e.g. "adds a new producer
   for dataset metadata", "widens what the agent sandbox can read")
2. What alternative, narrower change did you consider, and why didn't it work?
3. What existing invariant (explicit-error validation, lifecycle-axis
   independence, sandbox isolation, ...) does this change touch, and how is
   it preserved?
4. Which figure did you update? Edit the related `docs/assets/*.tex` source,
   regenerate the PDF, the SVG, and the PNG, and correct the text that
   describes the figure. If no figure changes, say why.
-->

## Checks run

<!-- List the exact commands you ran, e.g. `uv run pytest tests/test_intake.py`, `uv run pytest`,
`uv run tlabench validate-task ...`. Call out any expensive check
(TLC model-checking or Docker sandbox runs) you intentionally did
not run, and why. -->

## Checklist

- [ ] No invented protocol transitions, invariants, repairs, or finite bounds.
- [ ] `dataset/tasks/<task>/upstream/` (if touched) remains byte-for-byte imported, with pinned revision/hash/license updated through the supported workflow.
- [ ] Generated dataset records were synchronized with `uv run tlacurator sync`.
- [ ] Figures are current: if this PR changes a block, an edge, or a boundary in a figure, the `docs/assets/*.tex` source and the generated PDF, SVG, and PNG are updated here.
- [ ] No private evaluator paths, hidden module names, credentials, or local machine details exposed into public output.
