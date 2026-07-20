# Natural-language formalization task

## Protocol

Specify Byzantine broadcast in the authenticated-broadcast simulation lineage. Model Byzantine participants and preserve correctness, relay, and unforgeability.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `N, T, F`
- Variables: `Corr, Faulty, pc, rcvd, sent`
- Initialization/transition/specification operators present upstream:
  `Init, InitNoBcast, Next, Spec, SpecNoBcast`
- Upstream checker entry points: `SPECIFICATION Spec, SPECIFICATION SpecNoBcast`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
