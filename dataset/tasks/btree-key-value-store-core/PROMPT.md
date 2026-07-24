# Natural-language formalization task

## Model

Model an abstract single-operation key-value store. `Keys` and `Vals` are
finite sets. `MISSING` denotes an absent mapping and `NIL` denotes no current
operation, arguments, or result; both are distinct from values and operation
names.

## State

`dict` is a total map from keys to values or `MISSING`. `Ops` is exactly the
set of literal strings `{"get", "insert", "delete", "update"}`, and `op`
ranges over `Ops` or `NIL`; `args` holds one key or a key/value pair; `ret` is
a value, status, missing, or nil; and `state` is `"ready"` or `"working"`.
Initially every key is missing and no operation is active.

## Shared-memory interaction

Only one request is in flight. Each operation consists of a request transition
followed by its matching response transition.

## Transitions

- `GetReq(key)` records a get, clears the result, and enters working.
  `GetResp` returns the current value or `MISSING` and returns ready.
- `InsertReq(key, val)` records an insert. `InsertResp` inserts and returns
  `"ok"` exactly when the key is absent; otherwise it returns `"error"` and
  leaves the map unchanged.
- `UpdateReq(key, val)` records an update. `UpdateResp` updates and returns
  `"ok"` exactly when the key is present; otherwise it returns `"error"`.
- `DeleteReq(key)` records a delete. `DeleteResp` always returns `"ok"` and
  makes the key missing, whether or not it was present.

## Faults

There are no failures, concurrency, capacity bounds, or persistence effects.

## Fairness

Require weak fairness of the operation variable for the existentially
quantified delete-request action, matching the upstream behavior.

## Properties

`TypeOK` checks the exact domains of arguments, dictionary, operation, result,
and control state.

## Observable Interface

Expose exactly:

- Constants: `Keys`, `Vals`, `MISSING`, `NIL`
- Variables: `op`, `args`, `ret`, `state`, `dict`
- Actions: `GetReq(key)`, `GetResp`, `InsertReq(key, val)`, `InsertResp`,
  `UpdateReq(key, val)`, `UpdateResp`, `DeleteReq(key)`, `DeleteResp`
- Operators: `Ops`, `Init`, `Next`, `Spec`, `TypeOK`, `Present(key)`,
  `Absent(key)`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[abstract key-value-store model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/btree/kvstore.tla)
and [B-tree artifact documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/btree/README.md).
