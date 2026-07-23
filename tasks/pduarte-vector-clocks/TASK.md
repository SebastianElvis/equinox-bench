# Pduarte bounded vector clocks

## What this task is

This task models local events, vector-clock sends, and receive-side
pointwise-maximum merges over an unordered bounded network.

## Why it was chosen

- It tests causal metadata and message reordering without reducing to
  consensus or leader election.
- The exact MIT-licensed source provides a finite config and documentation.
- The saved previous clock makes monotonicity an explicit configured check.
- The three transition kinds create both causally ordered and concurrent
  states.

This task is source-ready but not semantically calibrated.

## Lineage

Its independent lineage is `bounded-vector-clock-causality`.

## References

- [Pinned repository](https://github.com/pduarte21/tla-plus-by-example/tree/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6)
- [VectorClocks.tla](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks/VectorClocks.tla)
- [VectorClocks.cfg](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks/VectorClocks.cfg)
- [Model documentation](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks/README.md)
- [MIT license](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/LICENSE)
