# Scalene signal-safe dictionary snapshot

## What it is

This task models a CPU-sampling signal handler that inserts a stack key into a
shared dictionary while the output thread iterates its keys. It compares live
dictionary iteration with iteration over an entry-time snapshot.

## Why it is chosen

This is a production concurrency bug with an upstream positive configuration
and an upstream negative control. Snapshot iteration safely visits exactly the
keys present at loop entry. Live iteration has a short counterexample in which
a handler insertion causes the modeled dictionary-size fault. This paired
source is useful for checking that an evaluator distinguishes intended failure
from infrastructure failure.

## References

- [Pinned TLA+ model](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/SignalSafety.tla)
- [Pinned fixed configuration](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/SignalSafety_Fix.cfg)
- [Pinned bug configuration](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/SignalSafety_Bug.cfg)
- [Pinned formal-model documentation](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/README.md#1-signal--iteration-safety--tlasignalsafetytla)
- [Apache-2.0 license](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/LICENSE)

## Source status

The model, both configurations, formal documentation, status report, and
license are copied byte-for-byte from the pinned commit. No transition,
property, constant, finite scope, or checker option was added or changed. The
bug configuration is expected to violate `NoIterationFault`; this is evidence
that the negative control works, not a package failure. Semantic calibration
remains a separate required step.
