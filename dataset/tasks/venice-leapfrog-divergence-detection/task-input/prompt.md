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

Every data write uses one selected source replica `src`, one key `k`, and
one value `v`. Except for the temporary record below, every log record for
`k` at a compared replica copies the `V7` entry of `k` at that replica after
the update. The record has the key `k`, the value of that entry, and the full
counter vector of that entry. A write changes only the named coordinates of a counter vector.

A symmetric write sets the `V7` entry of `k` at `"coloA"` and at `"coloB"` to
the value `v`. In both entries, it sets the `src` coordinate to the current
`V4` value of `src`. It appends one record to each log. It advances only the
`src` counter in `V4` by one.

An asymmetric write changes only `"coloA"`. It sets the `V7` entry of `k` at
`"coloA"` to the poison value. It sets the `src` coordinate of that entry to
the current `V4` value of `src`. It appends one record only to the `"coloA"`
log. It advances only the `src` counter in `V4` by one. It sets `V5` to true.

An eventually consistent write also uses a conflicting source `conf`. The
helper that selects a competing replica returns `conf`. `conf` is a fixed
element of `COLOS` other than `src`. With two source replicas, `conf` is the
other source replica. The write appends two records to the `"coloA"` log. The
first record has the key `k` and the temporary conflicting value. Its counter
vector is the `"coloA"` vector of `k` before the step, except at `conf`. At
`conf`, the vector holds the larger of the old coordinate and the current
`V4` value of `conf`. Then the `"coloA"` entry of `k` in `V7` takes the value
`v`. In that entry, the `src` coordinate becomes the current `V4` value of
`src`, and the `conf` coordinate becomes the current `V4` value of `conf`.
The second `"coloA"` record copies that new entry. The `"coloB"` entry of `k`
in `V7` takes the value `v`, and only its `src` coordinate becomes the current
`V4` value of `src`. The write appends one record to the `"coloB"` log. That
record copies the new `"coloB"` entry. The write advances only the `src`
counter in `V4` by one. The `conf` counter does not change. This creates
different histories without permanent data divergence.

A full vector control write applies to both replicas. It sets the
`"controlKey"` entry of `V7` at each compared replica to the control value and
to a copy of `V4` before the step. It appends one record to each log. Each
record copies the new control entry. Then it advances every source counter in
`V4` by one.

At each comparison, the checker first delivers a control write. It sets `V6`
to true exactly when some key in `V1` satisfies all of these conditions, and
otherwise sets `V6` to false:

- The `V10` entries of that key at `"coloA"` and `"coloB"` have unequal
  values.
- For every source replica, the `"coloB"` saved vector of the key is at least
  the `"coloA"` high-water mark.
- For every source replica, the `"coloA"` saved vector of the key is at least
  the `"coloB"` high-water mark.

These conditions use `V10` and `V8` before the step. In the same step, the
checker reads the record at the current `V9` index of each log before the
control write. It merges the counter vector of each record into the
high-water mark of that replica. The merge keeps the larger coordinate for
each source. The checker sets the `V10` entry for the key of each record to
the value and counter vector of that record. Then exactly one scan index can
advance. The `"coloB"` index advances when the new `"coloA"` high-water mark
is strictly greater than the new `"coloB"` high-water mark at every source.
Otherwise the `"coloA"` index advances. An index stays unchanged when it is
already at or beyond the length of its log before this step's control write.
Otherwise the index increases by one. The comparison has no other enabling
condition.

## Transitions

Preserve the two exact top-level source action boundaries.

- The write-delivery action increments `V3` and chooses a source, key, and
  value. It then nondeterministically performs a symmetric write, an
  asymmetric write, or an eventually consistent write. It does not change
  `V1`, `V6`, `V8`, `V9`, or `V10`.
- The comparison action delivers a control write. It computes the new `V6`
  result from the previously saved per-key scan state. It then updates the
  comparison scan state. It does not change `V1`, `V3`, or `V5`.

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
