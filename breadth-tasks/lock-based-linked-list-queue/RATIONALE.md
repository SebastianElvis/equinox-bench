# Lock-based linked-list queue

## What it is

This artifact is an executable PlusCal/TLA+ model of a concurrent linked-list
FIFO queue. Producers and consumers invoke multi-step enqueue and dequeue
procedures over explicit nodes, values, next/previous links, head and tail
pointers, and a shared lock. The module instantiates the repository's abstract
linearizable queue specification and checks a refinement property.

## Why it is chosen

The model exercises linked-structure invariants, bounded node allocation,
multi-step concurrent operations, mutual exclusion, and observational
refinement in one executable artifact. Upstream provides invariants, a
refinement property, a finite TLC configuration, and an Apache-2.0 license.

This is independent of the Herlihy–Wing task: it models a lock-protected
linked representation with allocation and deletion, not a nonblocking array
queue or a checker-only wrapper.

## References

- [Pinned executable specification](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LLLQueue.tla)
- [Pinned abstract-queue dependency](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LinearizableQueue.tla)
- [Pinned TLC configuration](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LLLQueue.cfg)
- [Pinned repository documentation](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/README.md)
- [Pinned Apache-2.0 license](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LICENSE)
- [Immutable upstream revision](https://github.com/lorin/tla-prophecy/tree/764fd974441d78594b86aaa32a6870eb58e0ca2c)

## Artifact status

The importer copied the executable root, its locally resolved TLA+ dependency,
the committed TLC configuration, documentation, and license byte-for-byte.
`breadth-task.yaml` records a SHA-256 digest for every copied file. The package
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
