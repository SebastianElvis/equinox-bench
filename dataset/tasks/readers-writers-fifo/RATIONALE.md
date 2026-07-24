# FIFO readers-writers admission

## Summary

Actors enqueue read or write requests in a single FIFO queue. Compatible
readers may be admitted while writers require exclusive access, and active
actors later finish.

## Why selected

This task is an accessible shared-memory anchor that still requires queue
ordering, compatibility, and nontrivial action guards. It provides a bridge
between simple phase machines and harder lock or concurrent-data-structure
tasks.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The head request controls admission; writers exclude all other active users;
readers cannot bypass an earlier writer; duplicate requests are constrained;
and finishing changes only the relevant active set. Accepting arbitrary
compatible requests would preserve mutual exclusion but violate FIFO behavior.

**Scope and assumptions.**

These configurations define machine-checking scopes. They do not change the protocol semantics.

- `small`: `public/small.cfg` with a 120-second timeout and a 100000-state limit.
- `medium`: `public/medium.cfg` with a 600-second timeout and a 1000000-state limit.
- `edge`: `public/edge.cfg` with a 120-second timeout and a 10000-state limit.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | a bounded source execution is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `satisfied` | the evaluator and machine-audited evidence are complete. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: a bounded source execution is not recorded.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The task is adapted from the MIT-licensed official TLA+ Examples corpus,
specifically its FIFO readers-writers lineage. The benchmark prompt, observable
API, bounded configurations, and hidden behavioral evidence are curated for
this evaluation.

**References.**

- [Official TLA+ ReadersWriters artifacts](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters)
