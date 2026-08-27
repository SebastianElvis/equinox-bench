# Natural-language formalization task

## Model

Model an abstract single-operation key-value store. `Keys` and `Vals` are
finite sets. `MISSING` denotes an absent mapping and `NIL` denotes no current
operation, arguments, or result. `MISSING` is distinct from values. `NIL` is
distinct from values, operation names, and `MISSING`.

## State

`V2` is a total map from keys to values or `MISSING`. `O2` is exactly the
set of literal strings `{"get", "insert", "delete", "update"}`, and `V3`
ranges over `O2` or `NIL`; `V1` holds one key or a key/value pair; `V4` is
a value, status, missing, or nil; and `V5` is `"ready"` or `"working"`.
Initially every key is missing and no operation is active.

## Shared-memory interaction

Only one request is in flight. Each operation consists of a request transition
followed by its matching response transition.

## Transitions

- `A3(key)` records a get, clears the result, and enters working.
  `A4` returns the current value or `MISSING` and returns ready.
- `A5(key, val)` records an insert. `A6` inserts and returns
  `"ok"` exactly when the key is absent; otherwise it returns `"error"` and
  leaves the map unchanged.
- `A7(key, val)` records an update. `A8` updates and returns
  `"ok"` exactly when the key is present; otherwise it returns `"error"`.
- `A1(key)` records a delete. `A2` always returns `"ok"` and
  makes the key missing, whether or not it was present.

## Faults

There are no failures, concurrency, capacity bounds, or persistence effects.

## Fairness

Require weak fairness of the operation variable for the existentially
quantified delete-request action, matching the source behavior.

## Properties

`O4` checks the exact domains of arguments, dictionary, operation, result,
and control state.

## Observable Interface

Expose exactly:

- Constants: `Keys`, `Vals`, `MISSING`, `NIL`
- Variables: `V3`, `V1`, `V4`, `V5`, `V2`
- Actions: `A3(key)`, `A4`, `A5(key, val)`, `A6`,
  `A7(key, val)`, `A8`, `A1(key)`, `A2`
- Operators: `O2`, `Init`, `Next`, `Spec`, `O4`, `O3(key)`,
  `O1(key)`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
