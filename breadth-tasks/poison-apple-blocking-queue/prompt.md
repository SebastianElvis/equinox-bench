# Natural-language formalization task

## Protocol

Model the poison-apple termination variant of the bounded blocking queue. Each producer sends one poison-apple slice for every consumer when it shuts down. A consumer terminates after consuming as many slices as there are producers. No extra global coordination primitive triggers poison insertion, so consumers scale down gradually as producers terminate.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block was mechanically extracted from the pinned upstream artifact and
its checker configuration. It is the only portion derived from executable
TLA+ rather than the linked upstream prose.

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `prod`, `cons`, `buffer`, `waitSet`
- Initialization/transition/specification operators: `Init`, `Next`, `Spec`, `SSpec`
- Upstream checker entry points: `SPECIFICATION SSpec`

Operator spelling is exact.
