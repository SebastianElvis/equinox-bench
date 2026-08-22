# Herlihy–Wing prophecy queue

## Summary

This module is an executable PlusCal/TLA+ model of the nonblocking
Herlihy–Wing array queue. Enqueue reserves an array position and fills it in
separate atomic steps; dequeue scans and atomically removes a value. The
selected source module augments that algorithm with a prophecy variable so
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

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the executable root, committed TLC configuration,
documentation, and license byte-for-byte. `hidden-eval-data/manifest.yaml` records a
SHA-256 digest for every copied file. The package remains `imported` until a
based on source documentation natural-language task prompt and private behavior source module are
curated; no benchmark-authored transition behavior have been added.

Pinned TLA+ Tools 1.7.4 parses the complete dependency closure. The unchanged
source TLC scope began normally and reached 5,194,831 distinct states before
the 120-second diagnostic limit, so it needs a curator-supplied smaller finite
configuration for the benchmark's exhaustive small check. This is a
build/execution diagnostic, not a behavior benchmark score.

**References.**

- [Pinned executable specification](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/HWQueueProphecy.tla)
- [Pinned TLC configuration](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/HWQueueProphecy.cfg)
- [Pinned repository documentation and derivation](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/README.md)
- [Pinned Apache-2.0 license](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LICENSE)
- [Herlihy and Wing, “Linearizability: A Correctness Condition for Concurrent Objects”](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf)
- [Immutable source revision](https://github.com/lorin/tla-prophecy/tree/764fd974441d78594b86aaa32a6870eb58e0ca2c)
