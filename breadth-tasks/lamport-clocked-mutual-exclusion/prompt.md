# Natural-language formalization task

## Protocol

Specify Lamport's distributed mutual-exclusion algorithm based on logical-clock ordering. Multiple processes exchange coordination information and must preserve mutual exclusion.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `N, maxClock, VARIABLES, clock, req, ack, network, crit`
- Variables: `clock, req, ack, network, crit`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
