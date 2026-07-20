# Natural-language formalization task

## Protocol

Specify the cigarette-smokers synchronization problem, coordinating an agent and smokers so that the participant whose missing ingredient is supplied can proceed.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Ingredients, Offers, VARIABLE, smokers, dealer`
- Variables: `smokers, dealer`
- Initialization/transition/specification operators present upstream:
  `FairSpec, Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
