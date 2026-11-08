# Natural-language formalization task

## Model

Model the externally allowed behavior of a globally replicated Cosmos DB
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

`Init` chooses one trace from `O1`, sets `V10` to one, and applies `A1` to its
first record. `O6(trace)` advances `V10` by one. It checks every field present
in the current record and updates only fields present in the next record.
`Next` either applies `O6` to the selected trace or stutters at its last
record. `Spec` applies weak fairness to `Next`.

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
regression trace. `O1` is a record with one field for each trace. The field
name is the string for that trace in `V1`, and the field value is the trace.
`O8` is the not-found record with value `NoValue` and log index zero. `O12` is
the tuple of the nine database variables, selected trace, and trace index.
`O4` requires
the interpreted behavior to satisfy the general Cosmos behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BoundedStaleness`, `ConsistentPrefix`, `EventualConsistency`, `Keys`, `NoValue`, `SessionConsistency`, `StalenessBound`, `StrongConsistency`, `Values`, `VersionBound`, `k1`, `k2`, `v1`, `v2`, `v3`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(trace)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O2`, `O3`, `O4`, `O5`, `O6(trace)`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
