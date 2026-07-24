# Natural-language formalization task

## Model

Specify an abstract reusable barrier for `N` processes. `N` is a positive
integer, and the process identifiers are exactly the integers from one
through `N`, inclusive. Every process must reach the barrier before any
process can leave it and begin the next phase.

## State

`pc` maps each process to one of two string-valued control locations. The
literal string `"b0"` denotes outside the barrier and `"b1"` denotes waiting
at the barrier. Initially every process is at `"b0"`.

## Communication

There are no messages or data values. Processes synchronize only through
their barrier locations.

## Transitions

The required parameterized action `b0(self)` lets process `self` move from
the `"b0"` location to `"b1"`. The required nullary action `b1` is enabled
only when every process is at `"b1"`; it moves all processes back to `"b0"`
simultaneously for the next phase. `Next` combines these two actions.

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
- Required actions and signatures: `b0(self)` and nullary `b1`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Property operators present upstream: `TypeOK, BarrierProperty`
- Upstream checker entry points: `SPECIFICATION Spec`
  and `INVARIANT TypeOK`

Preserve this legacy observable API exactly. Auxiliary state and helper
operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[typed checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/APBarrier.tla),
[abstract barrier module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/Barrier.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/README.md).
