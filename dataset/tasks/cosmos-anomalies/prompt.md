# Natural-language formalization task

## Model

Model the externally allowed behavior of a globally replicated Cosmos DB
collection without naming physical replicas or regions. Finite keys and
values are given, together with distinct consistency-level values and bounds
for version lag and staleness. The abstraction covers any failures by
nondeterministically permitting exactly the responses a server may return.

## State

Maintain an append-only logical write log, commit and read indices, and a
monotone epoch. Record the most recent read result, its key and requested
consistency level, all observed reads and writes, and the fixed write
consistency level. The anomaly monitor additionally records one selected
scripted trace and its interpretation index.

## Communication

A write appends one key/value/version entry. Reads return a value or not-found
plus log index, epoch, and session token. Strong, bounded-staleness, session,
consistent-prefix, and eventual reads impose different lower bounds on the
eligible log prefix. Commit/read indices may advance independently within
their ordering constraints, and an uncommitted suffix may be truncated.

## Transitions

- Initialize a write with a fresh log position and optionally a session token.
- A strong read observes the committed point. Bounded staleness limits both
  version lag and prefix distance. Session consistency respects a valid
  caller token. Consistent-prefix reads observe some prefix, and eventual
  reads may observe any admissible prefix.
- Update a session token from the returned read.
- Nondeterministically advance read and/or commit indices without exceeding
  the log; truncation removes only an uncommitted suffix and advances epoch.
- The anomaly monitor chooses a pinned trace and interprets its write, read,
  index-advance, and truncation events in order, retaining the underlying
  Cosmos behavior.

## Faults

The model permits dirty, stale, missing, and post-failover reads when allowed
by the selected consistency level. Failures are abstracted rather than
represented as process state.

## Fairness

`Spec` interprets a finite anomaly trace; `Live` requires eventual completion
of its trace index. Do not add stronger service fairness.

## Properties

The task must reproduce the source regression scenarios, including strong and
bounded-staleness dirty reads, consistency-level non-equivalences, durable
dirty reads, and the case where bounded-staleness reads coexist with
strong-consistency writes without enforcing the read bounds.

## Observable Interface

- Constants: `Keys, Values, NoValue, StrongConsistency, BoundedStaleness,
  SessionConsistency, ConsistentPrefix, EventualConsistency, VersionBound,
  StalenessBound, k1, k2, v1, v2, v3`
- Variables: `log, commitIndex, readIndex, epoch, read, readKey,
  readConsistency, writeHistory, WriteConsistencyLevel, AnomalyTrace,
  traceIdx`
- Required operators: `Init, Next, Spec, Live, CosmosSpec,
  StrongConsistencyDirtyReads, BoundedStalenessAllowsDirtyReads,
  ReadNonEquivalencies, DurableDirtyRead,
  BoundedStalenessAtStrongConsistencyDoesNotEnforceBounds`

Names are exact.

## Deliverables

Write an executable `Solution.tla` module implementing the database behavior
and anomaly-trace interpreter.

## Source record
- https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/AnomaliesCosmosDB.tla
- https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/README.md
