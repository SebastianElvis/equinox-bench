# cactus-rt real-time double buffer

## What this task is

This task asks an agent to reconstruct a single-reader, single-writer double
buffer. A real-time writer copies increasing values into one of two slots. A
reader uses an atomic control record and compare-and-swap to select a complete
slot without observing torn or stale data.

## Why it was chosen

- It comes from a real-time systems library and models production-oriented
  shared-memory communication.
- It combines non-atomic object copies with an atomic slot protocol.
- Its three assertions distinguish torn access and stale accepted data.
- It has a small exact upstream configuration that TLC can exhaust quickly.
- Its source history predates current frontier agents and includes several
  revisions of the formal model.

The package is source-ready. Hidden bidirectional semantic calibration remains
a separate required step before official scoring.

## References

- [Pinned repository](https://github.com/cactusdynamics/cactus-rt/tree/1ac871c818d4698684461e9fdbb6555c59cf549b)
- [Exact TLA+ model](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.tla)
- [Exact TLC configuration](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.cfg)
- [Matching C++ implementation](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/include/cactus_rt/experimental/lockless/spsc/realtime_writable_value.h)
- [Project documentation](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/README.md#real-time-safe-inter-thread-communication)
- [MPL-2.0 license](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/LICENSE)
