# Natural-language formalization task

## Protocol

Model the bounded blocking queue using separate sets for waiting consumers and waiting producers. Put and Get operations must update the buffer and the appropriate waiting set, and notification must wake eligible threads on the opposite side. The union of the two waiting sets corresponds to the abstract queue's waiting state.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block was mechanically extracted from the pinned upstream artifact and
its checker configuration. It is the only portion derived from executable
TLA+ rather than the linked upstream prose.

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `buffer`, `waitSetC`, `waitSetP`
- Initialization/transition/specification operators: `Init`, `Next`, `Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

Operator spelling is exact.
