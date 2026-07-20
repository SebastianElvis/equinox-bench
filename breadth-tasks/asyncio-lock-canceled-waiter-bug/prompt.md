# Natural-language formalization task

## Protocol

Model the historical asyncio lock variant where only waiting tasks may be canceled. A canceled waiter remains in the waiter sequence. Acquisition of an unlocked lock uses the historical guard that requires the waiter sequence to be empty, so canceled waiters can prevent a running task from acquiring and cause the documented deadlock.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block was mechanically extracted from the pinned upstream artifact and
its checker configuration. It is the only portion derived from executable
TLA+ rather than the linked upstream prose.

- Constants: `Tasks`, `running`, `acquired`, `waiting`, `wakeup`, `canceled`, `done`, `locked`, `unlocked`
- Variables: `waiters`, `lockState`, `taskStates`
- Initialization/transition/specification operators: `Init`, `Next`, `Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

Operator spelling is exact.
