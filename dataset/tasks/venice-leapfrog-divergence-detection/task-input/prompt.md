# Natural-language formalization task

## Model

Model an offline consistency checker for two active datastore
replicas. Each replica has a write-ahead log of committed key updates. Every
log record contains a key, value, and vector of source-replica counters. These
counters give causal coordinates and identify where each write originated.
The checker does not model or judge the datastore's conflict-resolution or
consensus algorithm.

Use finite sets `COLOS`, `KEYS`, and `VALUES`, and bound submitted data writes
with `MAX_WRITES`. The compared replicas are the fixed strings `"coloA"` and
`"coloB"`. A control key and value represent a capstone or heartbeat write.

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
records start with the value `"null"` and zero counters.

`V2`, `V7`, `V8`, `V9`, and `V10` are functions with the domain
`{"coloA", "coloB"}`. A counter vector is a function from `COLOS` to
natural numbers. Each log record in `V2` is a record with fields `"key"`,
`"value"`, and `"replicaCounters"`. The field `"key"` holds the key, the
field `"value"` holds the written value, and the field `"replicaCounters"`
holds the counter vector. Each entry of `V7` and `V10` is a record with only
the fields `"value"` and `"replicaCounters"`, with the same meanings.

The control key is the string `"controlKey"` and the control value is the
string `"controlValue"`. `V1` is `KEYS` together with `"controlKey"`. The
initial control record in each log has the key `"controlKey"`, the value
`"controlValue"`, and a zero counter vector. The poison value of an
asymmetric write is the string `"EVILPOISONPILLVALUE"`. The temporary
conflicting value of an eventually consistent write is the string
`"temporaryRecord"`.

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

- The write-delivery action increments `V3` and chooses a source, key, and
  value. It then nondeterministically performs a symmetric write, an
  asymmetric write, or an eventually consistent write.
- The comparison action delivers a control write. It computes the new `V6`
  result from the previously saved per-key scan state. It then updates the
  comparison scan state.

`Next` chooses either action. Preserve each described helper operation and its
parameters. The helper that selects a competing replica takes one replica
parameter.

## Faults

The asymmetric write is the modeled permanent replication fault. An
eventually consistent write is not a fault. It creates an asymmetric log
history but converged replica data. The checker must not report it as
divergence. Do not model crashes, Byzantine behavior, log corruption,
conflict-resolution internals, or more than the two compared replicas.

## Fairness

The behavior permits stuttering. It applies weak fairness only to the
comparison action. The write-delivery action has no fairness requirement.

## Properties

The safety property requires the checker never to report divergence while
`V5` is false. The liveness property requires permanent detection eventually,
and from then on always, after `V5` becomes true.

The exact model-checking wrapper also supplies two state constraints:
`O3` keeps `V3` no greater than `MAX_WRITES`, and
`O2` prevents adjacent control records in either
log. `O1` is the configured invariant requiring TLC's state level to
remain below 50. Preserve these source-defined checks; do not replace them
with a new finite scope.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `COLOS`, `KEYS`, `MAX_WRITES`, `VALUES`
- Variables: `V1`, `V10`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.
