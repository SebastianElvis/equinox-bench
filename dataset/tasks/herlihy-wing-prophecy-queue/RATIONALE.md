# Herlihy–Wing prophecy queue

## Summary

This artifact is an executable PlusCal/TLA+ model of the nonblocking
Herlihy–Wing array queue. Enqueue reserves an array position and fills it in
separate atomic steps; dequeue scans and atomically removes a value. The
selected upstream module augments that algorithm with a prophecy variable so
that the repository can study refinement to a sequential FIFO queue.

## Why selected

The queue is a canonical example where linearizability cannot be established
by a simple refinement mapping. Its split enqueue, concurrent scans, and
prophecy-constrained dequeue make it substantially richer than a sequential
queue encoding. The repository supplies the transition system, a finite TLC
configuration, detailed derivation prose, and an Apache-2.0 license.

This is independent of the linked-list queue task: it uses a nonblocking
array representation and the Herlihy–Wing operation protocol, rather than a
lock-protected dynamically linked representation.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | a semantic validation record is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: a semantic validation record is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Source record

The importer copied the executable root, committed TLC configuration,
documentation, and license byte-for-byte. `task.yaml` records a
SHA-256 digest for every copied file. The package remains `imported` until a
source-grounded natural-language task prompt and private semantic golden spec are
curated; no benchmark-authored transition semantics have been added.

Pinned TLA+ Tools 1.7.4 parses the complete dependency closure. The unchanged
upstream TLC scope began normally and reached 5,194,831 distinct states before
the 120-second diagnostic limit, so it needs a curator-supplied smaller finite
configuration for the benchmark's exhaustive-small gate. This is a
build/execution diagnostic, not a semantic benchmark score.

**References.**

- [Pinned executable specification](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/HWQueueProphecy.tla)
- [Pinned TLC configuration](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/HWQueueProphecy.cfg)
- [Pinned repository documentation and derivation](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/README.md)
- [Pinned Apache-2.0 license](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LICENSE)
- [Herlihy and Wing, “Linearizability: A Correctness Condition for Concurrent Objects”](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf)
- [Immutable upstream revision](https://github.com/lorin/tla-prophecy/tree/764fd974441d78594b86aaa32a6870eb58e0ca2c)
