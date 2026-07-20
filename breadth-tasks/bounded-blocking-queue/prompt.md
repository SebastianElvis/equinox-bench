# Natural-language formalization task

## Protocol

Model a bounded blocking queue shared by producer and consumer threads. Producers put values into the buffer and consumers get values from it. An operation that cannot proceed joins the waiting set; successful opposite-side activity notifies waiting threads. Scheduling and action-level fairness must follow the documented queue behavior.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block was mechanically extracted from the pinned upstream artifact and
its checker configuration. It is the only portion derived from executable
TLA+ rather than the linked upstream prose.

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `buffer`, `waitSet`
- Initialization/transition/specification operators: `Init`, `Next`, `FairSpec`
- Upstream checker entry points: `SPECIFICATION FairSpec`

Operator spelling is exact.
