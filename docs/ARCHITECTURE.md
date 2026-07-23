# Architecture overview

This is a descriptive, non-normative overview of how the pieces in this
repository fit together. It does not override any policy document. For
authoritative rules see `docs/ARTIFACT-FIRST-DATASET.md`,
`docs/SOURCE-ADMISSION.md`, `docs/TASK-STATE.md`, `docs/CURATOR_GUIDE.md`,
`docs/SCORING.md`, and `docs/SECURITY.md`.

![TLA-AgentBench architecture](assets/architecture.svg)

## Reading the diagram

The system is a trust pipeline with a hard boundary between what an agent can
influence and what can move the official score.

1. **Provenance & curation** (offline, one-time per task). Upstream
   TLA+/PlusCal repositories are pinned by commit hash and imported
   byte-for-byte; nothing about their transition system is invented or
   repaired. This is recorded in `registry/source-registry.yaml` and
   `registry/breadth-selection.yaml`.
2. **Task package** (`breadth-tasks/<task>/`). The pinned upstream artifact
   plus a mechanically generated namespace, a prose-derived prompt, a
   semantic contract, and finite configuration.
3. **Agent under test**. A frontier agent (Claude, Codex, ...) sees only the
   prompt inside a network-disabled sandbox — no protocol names, citations,
   or upstream identifiers — and produces a candidate `Solution.tla`.
4. **Evaluator** (network-disabled Docker sandbox), staged cheapest-first:
   simple diagnostics (SANY/TLC syntax and config) gate a bounded semantic
   evaluator that compares the candidate against the upstream oracle in both
   behavioral directions.
5. **Calibration gate** (human review, fail-closed). Diagnostic and semantic
   evaluator results are informative but never self-certifying. A task only
   becomes `accepted` after two independent reviewers confirm all ten
   required checks in `docs/CALIBRATION-DECISIONS.md`, hash-linked to
   evidence under `calibration/`.
6. **Task-state registry**. `registry/semantic-readiness.yaml` tracks source
   readiness, diagnostics, mechanical binding, exact-source identity,
   calibration, and official-score eligibility as independent axes — a
   syntax pass never implies semantic correctness, and an exact-identity
   pass never implies calibration.
7. **Official score**. Computed only from tasks whose blocker list is empty
   and whose calibration decision is `accepted`. Rejected tasks loop back to
   curation as replacement candidates rather than silently lowering the
   score.

## Regenerating the diagram

The diagram source is `docs/assets/architecture.dot`. Regenerate the
rendered files with Graphviz after editing it:

```sh
dot -Tsvg docs/assets/architecture.dot -o docs/assets/architecture.svg
dot -Tpng -Gdpi=150 docs/assets/architecture.dot -o docs/assets/architecture.png
```
