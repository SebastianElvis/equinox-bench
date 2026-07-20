# Release/acquire sequence ring

## Summary

This task is a bounded multi-producer, multi-consumer ring in which claiming,
buffering, release publication, acquire reading, and read completion are
separate transitions. Each producer has a FIFO of ordinary stores. A sequence
is not globally published until `FlushRelease` makes both its cell and release
marker visible; consumers may read it only through the matching acquire step.

It is a semantic weak-memory variant of the SC `sequence-ring-multicast` task,
not a paraphrase. The SC task writes the cell at claim time and publishes in a
second action. Here a claimed value can remain absent from global memory,
different producer buffers can drain out of order, and progress additionally
depends on release-flush fairness. An SC implementation therefore rejects
required delayed-visibility traces and lacks three required actions and an
observable buffer.

## Why selected

The task probes whether an agent can translate prose about release/acquire
synchronization into an executable state machine without treating the release
marker as an ordinary flag or exposing a cell before publication. It combines
bounded ring reuse, per-consumer multicast order, multi-producer publication
gaps, split operations, FIFO buffering, safety, and fairness-sensitive
liveness. These are precisely the distinctions on which syntax-only or
SC-by-default specifications tend to fail.

## Key semantic discriminators

- `BeginWrite` claims but does not write global memory.
- `BufferWrite` creates an observable pending ordinary store but is not a
  release.
- `FlushRelease` is FIFO per producer and exposes the cell and marker
  together.
- Independent producer buffers allow a later sequence to release before an
  earlier one.
- Acquire reads require both the publication marker and exact matching cell.
- Strong release-flush fairness is necessary in addition to program-step and
  reader fairness.

## Provenance

This is a newly authored semantic variant of the artifact-backed
multi-producer/multi-consumer sequence ring. It uses a bounded operational
release/acquire abstraction for benchmark-scale exhaustive checking; it does
not purport to implement the full axiomatic C11 model.

## References

The lineage is grounded in the LMAX Disruptor sequence-ring design and in the
C11 release/acquire memory model:

- [TLA+ Examples: Disruptor](https://github.com/tlaplus/Examples/tree/master/specifications/Disruptor)
- [LMAX Disruptor technical paper](https://lmax-exchange.github.io/disruptor/disruptor.html)
- [ISO/IEC 9899:2011 committee draft N1570, atomics and memory ordering](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf)
- [Batty et al., *Mathematizing C++ Concurrency*, POPL 2011](https://www.cl.cam.ac.uk/~pes20/cpp/popl085ap-sewell.pdf)

The oracle and prompt are newly authored for this benchmark. They do not copy
source prose or code.
