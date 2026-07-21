# Scalene signal-queue lock topology

## What it is

This task models the lock and queue topology used by Scalene's three signal
queue workers, its main output thread, and its signal handler. Each worker can
hold only its own lock. The output thread acquires all worker locks in a fixed
order. The signal handler performs a lock-free queue insertion.

## Why it is chosen

This is a small but useful production concurrency model. It combines per-worker
locks, ordered multi-lock acquisition, asynchronous signal handling, deadlock
freedom, and a temporal progress property. The upstream finite configuration
checks three workers and completes quickly, so it is suitable for early agent
diagnostics and later exact semantic binding.

## References

- [Pinned TLA+ model](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/Deadlock.tla)
- [Pinned TLC configuration](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/Deadlock.cfg)
- [Pinned formal-model documentation](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/README.md#2-deadlock-freedom--signal-safety--tladeadlocktla)
- [Pinned repository](https://github.com/plasma-umass/scalene/tree/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal)
- [Apache-2.0 license](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/LICENSE)

## Source status

The model, configuration, formal documentation, status report, and license are
copied byte-for-byte from the pinned commit. No transition, property, constant,
finite scope, fairness condition, or checker option was added or changed.
Semantic calibration remains a separate required step.
