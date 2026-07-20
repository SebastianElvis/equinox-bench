# Natural-language formalization task

## Protocol

Specify a consensus protocol designed to decide in one communication step under a clean-crash computation model. Preserve validity, agreement, weak agreement, and termination.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `N, F, T, Values, Bottom, VARIABLES, pc, v, dValue, bcastMsg, rcvdMsg`
- Variables: `pc, v, dValue, bcastMsg, rcvdMsg`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
