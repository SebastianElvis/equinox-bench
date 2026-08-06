# Natural-language formalization task

## Model

Model LeapFrog, an offline consistency checker for two active datastore
replicas. Each replica has a write-ahead log of committed key updates. Every
log record contains a key, value, and vector of source-replica counters. These
counters give causal coordinates and identify where each write originated.
The checker does not model or judge the datastore's conflict-resolution or
consensus algorithm.

Use finite sets `COLOS`, `KEYS`, and `VALUES`, and bound submitted data writes
with `MAX_WRITES`. The compared replicas are the fixed names `coloA` and
`coloB`. A control key and value represent a capstone or heartbeat write.

## State

`V2` maps each compared replica to its ordered log. `V4` maps each
source replica to its next monotonically increasing coordinate.
`V7` maps each compared replica and key to its current value and
merged counter vector. `V5` records that asymmetric delivery has
made committed data permanently divergent. `V6` records the
checker's verdict.

`V9` gives the current scan position in each log.
`V8` gives the greatest observed coordinate from each
source at each compared replica. `V10` stores the last
scanned record for every key and compared replica. `V1` includes the
data keys and control key. `V3` counts submitted data writes.

Initially there are no submitted data writes or divergence flags. Each
source-replica counter starts at one. Both logs contain one zero-vector control
record. Scan indexes start at one, high-water marks start at zero, and all key
records start with the value `null` and zero counters.

## Communication

A symmetric write applies the same key and value to both compared replicas,
appends one record to each log, and advances the selected source counter. An
asymmetric write applies a poison value only at `coloA`, appends only there,
and sets `V5`.

An eventually consistent write records a temporary conflicting update and
its correction at `coloA`, while `coloB` receives only the converged value.
This creates different histories without permanent data divergence. A full
vector control write applies to both replicas and advances every source
counter.

At each comparison, the checker delivers a control write, scans the current
record from both logs, merges their counters into the high-water marks, saves
the latest records by key, and advances one scan index. It reports divergence
only when the latest records share a key, have unequal values, and each saved
record's counter vector is at least the other replica's high-water mark for
every source replica.

## Transitions

Preserve the two exact top-level source action boundaries.

- `DeliverWrite` increments `V3`, chooses a source, key, and value, then
  nondeterministically performs `SymmetricWrite`, `AsymmetricWrite`, or
  `EventuallyConsistentWrite`.
- `LeapFrogCompare` performs `DeliverControlWrite`, computes the new
  `V6` result from the previously saved per-key scan state,
  and performs `UpdateLeapFrogStates`.

`Next` chooses either action. Preserve the source helper operators and their
parameters, including the source spelling `SelectCompeteingColo(colo)`.

## Faults

`AsymmetricWrite` is the modeled permanent replication fault. An eventually
consistent write is not a fault: it creates an asymmetric log history but
converged replica data and must not be reported as divergence. Do not model
crashes, Byzantine behavior, log corruption, conflict-resolution internals,
or more than the two compared replicas.

## Fairness

The behavior permits stuttering and applies weak fairness only to
`LeapFrogCompare`. There is no fairness requirement for `DeliverWrite`.

## Properties

`Safe` requires the checker never to report divergence while
`V5` is false. `Live` requires permanent detection eventually, and
from then on always, after `V5` becomes true.

The exact model-checking wrapper also supplies two state constraints:
`O3` keeps `V3` no greater than `MAX_WRITES`, and
`O2` prevents adjacent control records in either
log. `O1` is the configured invariant requiring TLC's state level to
remain below 50. Preserve these source-defined checks; do not replace them
with a new finite scope.

## Observable Interface

Expose exactly:

- Constants: `COLOS`, `KEYS`, `VALUES`, `MAX_WRITES`
- Variables: `V2`, `V4`, `V5`, `V6`,
  `V7`, `V9`, `V8`,
  `V10`, `V1`, `V3`
- Actions: `DeliverWrite`, `LeapFrogCompare`
- Core operators: `Init`, `Next`, `Spec`, `Safe`, `Live`, `vars`,
  `leapfrogVars`, `comparingReplicas`, `controlKey`, `controlValue`,
  `temporaryValue`, `null`
- Write and comparison helpers: `MergeRowReplicaCounters(r1, r2)`,
  `MergeKVRecords(r1, r2)`,
  `BuildWALRecord(newKey, newValue, newreplicaCounters)`,
  `SymmetricWrite(sourceColo, newKey, newValue)`,
  `AsymmetricWrite(sourceColo, newKey, newValue)`,
  `EventuallyConsistentWrite(sourceColo, conflictingColo, newKey, newValue)`,
  `SymmetricWriteWithFullVector(newKey, newValue)`,
  `UpdateLeapFrogStates`, `DeliverControlWrite`, and
  `SelectCompeteingColo(colo)`
- Wrapper operators: `O3`, `O2`,
  `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.
