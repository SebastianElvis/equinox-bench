# Natural-language formalization task

## Protocol

Specify an unreliable failure detector in a clean-crash computation model following the Chandra-Toueg lineage. Preserve strong completeness and eventual strong accuracy.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Messages, Boxes, Proc, d0, SendPoint, PredictPoint, N, T, DELTA, PHI`
- Variables: `inTransit, inDelivery, suspected, delta, fromLastHeard, localClock, outgoingMessages, procPause, moved, failed, F`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
