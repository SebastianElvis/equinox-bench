# Source and semantic-variant audit

- Parent lineage: multi-producer/multi-consumer sequence ring.
- Parent artifact: [TLA+ Examples Disruptor](https://github.com/tlaplus/Examples/tree/master/specifications/Disruptor).
- Algorithm background: [LMAX Disruptor technical paper](https://lmax-exchange.github.io/disruptor/disruptor.html).
- Memory-order primary text: [C11 committee draft N1570](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf), especially atomic release/acquire ordering.
- Formal memory-model background: [Batty et al., POPL 2011](https://www.cl.cam.ac.uk/~pes20/cpp/popl085ap-sewell.pdf).

This task deliberately uses a bounded operational abstraction, not the full
C11 axiomatic execution model. Its producer FIFO represents pending ordinary
stores. `FlushRelease` atomically exposes the modeled cell store and release
marker, and `BeginRead` is the only acquire observation. It excludes relaxed
cell reads, release sequences across RMWs, compiler reorderings, mixed-size
accesses, undefined behavior, and out-of-thin-air questions.

The semantic delta from the parent is observable and testable: claims no
longer modify `slots`; producer-local buffered stores can remain pending;
buffers of distinct producers can release out of order; and termination
requires release-flush fairness. This is therefore a semantic variant rather
than a paraphrase.
