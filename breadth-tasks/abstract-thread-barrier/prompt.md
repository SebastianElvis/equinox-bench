# Natural-language formalization task

## Model

Specify an abstract reusable barrier for `N` processes. Every process must
reach the barrier before any process can leave it and begin the next phase.

## State

`pc` maps each process to either the outside-barrier location or the
at-barrier location. Initially every process is outside.

## Communication

There are no messages or data values. Processes synchronize only through
their barrier locations.

## Transitions

An outside process may independently arrive at the barrier. The release step
is enabled only when every process is at the barrier; it moves all processes
back outside simultaneously for the next phase. `Next` combines arrival and
release.

## Faults

There are no process failures, timeouts, or partial barrier releases.

## Fairness

`Spec` permits stuttering and imposes no explicit fairness.

## Properties

The typing property restricts every control value to the two barrier
locations. The barrier safety property requires that a process at the barrier
cannot leave while any other process remains outside.

## Observable Interface

- Constants: `N`
- Variables: `pc`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Property operators present upstream: `TypeOK, BarrierProperty`
- Upstream checker entry points: `SPECIFICATION Spec`
  and `INVARIANT TypeOK`

Preserve this legacy observable API exactly. Auxiliary state and helper
operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Provenance

Grounded in the pinned TLA+ Examples
[typed checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/APBarrier.tla),
[abstract barrier module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/Barrier.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/README.md).
