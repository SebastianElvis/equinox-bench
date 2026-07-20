# Natural-language formalization task

## Protocol

Specify asynchronous agreement in a Byzantine computation model, following the Bracha-Toueg consensus and broadcast lineage. Preserve correctness, agreement, and unforgeability.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `N, T, F`
- Variables: `nSntE, nSntR, nRcvdE, nRcvdR, nByz, pc`
- Initialization/transition/specification operators present upstream:
  `Init, Init0, Init1, Next, Spec, Spec0`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
