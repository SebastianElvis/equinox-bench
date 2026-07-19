# `scored-003` EEMARQ source and rights audit

## Primary source

- Gal Sheffi, Pedro Ramalhete, and Erez Petrank,
  [“EEMARQ: Efficient Lock-Free Range Queries with Memory
  Reclamation”](https://doi.org/10.4230/LIPIcs.OPODIS.2022.5),
  OPODIS 2022, LIPIcs 253, article 5.
- [arXiv manuscript](https://arxiv.org/abs/2210.17086).
- [Author artifact at audited revision
  `eb016e508308384b62fb2b071ed1dd8d88386169`](https://github.com/galisheffi/EEMARQ/tree/eb016e508308384b62fb2b071ed1dd8d88386169).

The paper is CC BY 4.0. The audited artifact revision contains no `LICENSE`,
`COPYING`, or equivalent grant, so it is cited and inspected but no artifact
source is redistributed.

## Relationship to the source

This task is an independently authored bounded protocol abstraction, not a
source-code transcription. It follows Algorithms 1 and 2 and Sections
3.1–3.3 for four coupled mechanisms:

1. physical successor-copy trimming rather than removal at marking;
2. helper-installed update timestamps as linearization points;
3. timestamped range traversal through current `next` and immutable `prior`
   history;
4. VBR birth/version validation, retirement, address reuse, and rollback to
   operation-specific checkpoints.

The oracle adds a finite `mapHistory` solely to make snapshot equality
machine-checkable. It excludes the optional external search index, weak
memory, probability, unbounded allocation, and timestamp/epoch wraparound.

## Why selected

The task forces an agent to compose a linearizable map, multiversion range
queries, helping, physical deletion, and memory reclamation. Models that look
correct under ordinary set invariants can still return mixed-time ranges,
follow a reused prior address, linearize deletion at marking, or erase the
post-mark rollback checkpoint. Each of these errors has a short retained
machine witness.

## Progress boundary

Version 1 is intentionally safety-only. Section 3.3 describes repeated range
rollback after a prior target is reallocated and presents timestamp refresh as
reducing its probability, not proving deterministic starvation freedom.
Accordingly `Liveness == TRUE`; no fairness cases are claimed or required.

## Rights and disposition

The prompt is new CC BY 4.0 benchmark text. The oracle, PlusCal realization,
traces, mutants, and evaluator evidence are new Apache-2.0 material. Selected
for the private pilot pending independent Expert B review. Networkless Docker
verification is complete.

## Frozen refreeze

The source-derived semantics above are frozen at task digest
`sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.
The networkless Docker direct score artifact has SHA-256
`8579272834c1da49c9b0e6ea26c3a850e7035ced0a802e9863eb3c3c9989dbc1`;
the genuine PlusCal score artifact has SHA-256
`870d902476d4c19f621424c7771bdac703d78a14de8137a866f5fcf356f8b9f3`.
Both pass all ten mandatory gates in evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
