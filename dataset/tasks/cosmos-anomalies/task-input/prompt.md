# Natural-language formalization task

## Model

Model the externally allowed behavior of a globally replicated document-database
collection without naming physical replicas or regions. Finite keys and
values are given, together with distinct consistency-level values and bounds
for version lag and staleness. The abstraction covers any failures by
nondeterministically permitting exactly the responses a server may return.

## State

`V5` is the logical write log. `V3`, `V8`, and `V4` are the commit index,
read index, and epoch. `V6`, `V9`, and `V7` are the most recent read-result
set, key, and consistency level. `V11` is the bag of write-history records.
`V2` is the fixed write consistency level. `V1` selects one scripted trace,
and `V10` is its interpretation index.

Each entry of `V5` is a record with fields `"key"` and `"value"`. Each element
of `V6` is a read result: a record with fields `"value"` and `"logIndex"`.
`"logIndex"` is the log position of the value read; the not-found result has
log index zero. Each element of the bag `V11` is a record with fields
`"token"`, `"key"`, `"value"`, and `"state"`. `"token"` is the session token
of the write: a record with fields `"epoch"` and `"checkpoint"`, where
`"checkpoint"` is the log position of the write. `"state"` is `"init"` while
the write is in progress, `"succeeded"` after the client sees success, and
`"failed"` after the client sees failure. `V1` is one of the strings
`"StrongConsistencyDirtyReads"`, `"BoundedStalenessAllowsDirtyReads"`,
`"ReadNonEquivalencies"`, `"DurableDirtyRead"`,
`"BoundedStalenessAtStrongConsistencyDoesNotEnforceBounds"`, and
`"PastedFromTrace"`. These strings name the six scripted traces in the order
of the Properties section.

## Communication

A write appends one key/value entry. Reads return a value or not-found
plus log index, epoch, and session token. Strong, bounded-staleness, session,
consistent-prefix, and eventual reads impose different lower bounds on the
eligible log prefix. Commit/read indices may advance independently within
their ordering constraints, and an uncommitted suffix may be truncated.

## Transitions

The candidate does not execute the general database actions directly. They
define `O4`, which is a property of the scripted behavior. In that general
behavior, writes append at fresh positions, reads obey their consistency
rules, indices can advance within the log, and truncation removes an
uncommitted suffix and advances the epoch.

Each trace is a sequence of records. A record assigns values to some of the
nine database variables. `Init` chooses one trace from `O1`, sets `V1` to its
name, sets `V10` to one, and applies `A1` to its first record. `A1(trace)`
sets `V2` to the write consistency level of that first record, and sets each
other database variable to the value that the first record assigns. The first
record of every trace assigns all nine database variables. `O6(trace)` is
enabled only when `V10 + 1` is a position in the trace. It advances `V10` by
one. It checks every field present in the current record. It sets each
variable that the next record assigns to that value, and it keeps every other
variable unchanged. `V2` never changes after the initial state. `Next` either
applies `O6` to the selected trace and keeps `V1` unchanged, or stutters on all
variables when `V10` equals the trace length. `Spec` applies weak fairness to
`Next`.

## Faults

The model permits dirty, stale, missing, and post-failover reads when allowed
by the selected consistency level. Failures are abstracted rather than
represented as process state.

## Fairness

`Spec` interprets a finite anomaly trace; `O7` requires eventual completion
of its trace index. Do not add stronger service fairness.

## Properties

`O11`, `O2`, `O10`, `O5`, `O3`, and `O9` are the scripted traces for strong
dirty reads, bounded-staleness dirty reads, read non-equivalences, durable
dirty reads, bounded-staleness reads under strong writes, and the pasted
regression trace. The lists below give each trace. Each numbered item is one
record, and it lists only the variables that the record assigns. The lists
use these abbreviations:

- `E(k, v)` is the log entry `[key |-> k, value |-> v]`.
- `R(v, i)` is the read result `[value |-> v, logIndex |-> i]`. `O8` is
  `R(NoValue, 0)`.
- `H(c, k, v, s)` is the write-history record with `"key"` `k`, `"value"`
  `v`, and `"state"` `s`. Its `"token"` is the session token with `"epoch"`
  1 and `"checkpoint"` `c`.
- `bag(x, y)` is the bag that holds each listed record exactly once. The
  bag maps each listed record to the count 1. `bag()` is the empty bag, which
  is the function with an empty domain.
- `D` is the default first record: `V8 = 0`, `V3 = 0`, `V5 = <<>>`,
  `V4 = 1`, `V11 = bag()`, `V6 = {O8}`, `V9 = k1`, and
  `V7 = EventualConsistency`.

`O11` fixes `V2 = StrongConsistency`:

1. `D`.
2. `V8 = 0`, `V5 = <<E(k1, v1)>>`, `V4 = 1`, `V3 = 0`,
   `V11 = bag(H(1, k1, v1, "init"))`.
3. `V9 = k1`, `V6 = {O8, R(v1, 1)}`, `V7 = EventualConsistency`.
4. `V9 = k1`, `V6 = {O8}`, `V7 = StrongConsistency`.
5. `V8 = 0`, `V5 = <<>>`, `V4 = 2`, `V3 = 0`.
6. `V9 = k1`, `V6 = {O8}`, `V7 = EventualConsistency`.

`O2` fixes `V2 = BoundedStaleness`:

1. `D`.
2. `V5 = <<E(k1, v1)>>`, `V11 = bag(H(1, k1, v1, "init"))`, `V3 = 0`.
3. `V3 = 0`, `V9 = k1`, `V6 = {O8, R(v1, 1)}`, `V7 = BoundedStaleness`.

`O10` fixes `V2 = StrongConsistency`:

1. `D`.
2. `V5 = <<E(k1, v1)>>`, `V11 = bag(H(1, k1, v1, "init"))`.
3. `V5 = <<E(k1, v1), E(k1, v2)>>`,
   `V11 = bag(H(1, k1, v1, "init"), H(2, k1, v2, "init"))`.
4. `V3 = 1`.
5. `V11 = bag(H(1, k1, v1, "succeeded"), H(2, k1, v2, "init"))`.
6. `V7 = StrongConsistency`, `V9 = k1`, `V6 = {R(v1, 1)}`.
7. `V7 = BoundedStaleness`, `V9 = k1`, `V6 = {R(v1, 1), R(v2, 2)}`.
8. `V7 = SessionConsistency`, `V9 = k1`, `V6 = {R(v2, 2)}`.
9. `V7 = ConsistentPrefix`, `V9 = k1`,
   `V6 = {O8, R(v1, 1), R(v2, 2)}`.
10. `V7 = EventualConsistency`, `V9 = k1`,
    `V6 = {O8, R(v1, 1), R(v2, 2)}`.

`O5` fixes `V2 = StrongConsistency`:

1. `D`.
2. `V5 = <<E(k1, v1)>>`, `V11 = bag(H(1, k1, v1, "init"))`.
3. `V11 = bag(H(1, k1, v1, "failed"))`.
4. `V3 = 1`.
5. `V7 = StrongConsistency`, `V9 = k1`, `V6 = {R(v1, 1)}`.

`O3` fixes `V2 = StrongConsistency`:

1. `D`.
2. `V5 = <<E(k1, v1)>>`, `V11 = bag(H(1, k1, v1, "init"))`.
3. `V5 = <<E(k1, v1), E(k1, v2)>>`,
   `V11 = bag(H(1, k1, v1, "init"), H(2, k1, v2, "init"))`.
4. `V5 = <<E(k1, v1), E(k1, v2), E(k1, v3)>>`,
   `V11 = bag(H(1, k1, v1, "init"), H(2, k1, v2, "init"),
   H(3, k1, v3, "init"))`.
5. `V7 = BoundedStaleness`, `V9 = k1`,
   `V6 = {O8, R(v1, 1), R(v2, 2), R(v3, 3)}`.

`O9` fixes `V2 = BoundedStaleness`. Each of its records assigns all eight
other database variables:

1. `V5 = <<>>`, `V4 = 1`, `V6 = {O8}`, `V9 = k1`,
   `V7 = StrongConsistency`, `V3 = 0`, `V8 = 0`, `V11 = bag()`.
2. `V5 = <<E(k2, v1)>>`, `V4 = 1`, `V6 = {O8}`, `V9 = k1`,
   `V7 = StrongConsistency`, `V3 = 0`, `V8 = 0`,
   `V11 = bag(H(1, k2, v1, "init"))`.
3. `V5 = <<E(k2, v1)>>`, `V4 = 1`, `V6 = {O8, R(v1, 1)}`, `V9 = k2`,
   `V7 = BoundedStaleness`, `V3 = 0`, `V8 = 0`,
   `V11 = bag(H(1, k2, v1, "init"))`.

`O1` is a record with one field for each trace. The field
name is the string for that trace in `V1`, and the field value is the trace.
`O8` is the not-found record with value `NoValue` and log index zero. `O12` is
the tuple of the nine database variables, selected trace, and trace index.
`O4` requires
the interpreted behavior to satisfy the general database behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BoundedStaleness`, `ConsistentPrefix`, `EventualConsistency`, `Keys`, `NoValue`, `SessionConsistency`, `StalenessBound`, `StrongConsistency`, `Values`, `VersionBound`, `k1`, `k2`, `v1`, `v2`, `v3`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(trace)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O2`, `O3`, `O4`, `O5`, `O6(trace)`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
