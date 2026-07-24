# Lock-based linked-list queue

## Summary

This artifact is an executable PlusCal/TLA+ model of a concurrent linked-list
FIFO queue. Producers and consumers invoke multi-step enqueue and dequeue
procedures over explicit nodes, values, next/previous links, head and tail
pointers, and a shared lock. The module instantiates the repository's abstract
linearizable queue specification and checks a refinement property.

## Why selected

The model exercises linked-structure invariants, bounded node allocation,
multi-step concurrent operations, mutual exclusion, and observational
refinement in one executable artifact. Upstream provides invariants, a
refinement property, a finite TLC configuration, and an Apache-2.0 license.

This is independent of the Herlihy–Wing task: it models a lock-protected
linked representation with allocation and deletion, not a nonblocking array
queue or a checker-only wrapper.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the executable root, its locally resolved TLA+ dependency,
the committed TLC configuration, documentation, and license byte-for-byte.
`task.yaml` records a SHA-256 digest for every copied file. The package
remains `imported` until a source-grounded natural-language task prompt and
private semantic oracle are curated; no benchmark-authored transition
semantics have been added.

Pinned TLA+ Tools 1.7.4 parses the complete dependency closure. The unchanged
upstream TLC scope began normally and reached 2,564,742 distinct states before
the 120-second diagnostic limit. SANY also reports that the embedded generated
translation differs from a current retranslation; the imported bytes remain
untouched. The task therefore needs a curator-supplied smaller finite
configuration and translation audit before promotion. This is a
build/execution diagnostic, not a semantic benchmark score.

**References.**

- [Pinned executable specification](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LLLQueue.tla)
- [Pinned abstract-queue dependency](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LinearizableQueue.tla)
- [Pinned TLC configuration](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LLLQueue.cfg)
- [Pinned repository documentation](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/README.md)
- [Pinned Apache-2.0 license](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LICENSE)
- [Immutable upstream revision](https://github.com/lorin/tla-prophecy/tree/764fd974441d78594b86aaa32a6870eb58e0ca2c)
