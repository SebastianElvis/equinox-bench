# Natural-language formalization task

## Model

Model a connected loop-free undirected graph. `O10` is `1..5`. `O1` is
`{{1,2}, {1,5}, {3,4}, {3,5}, {4,5}}`. Nodes may become inactive through
pruning.

## State

Per node, `V1` is the active flag, `V5` is the phase, `V2` is the
incoming-neighbor set, `V4` is the outgoing-neighbor set, and `V3` is the
mailbox set. `O8(n)` is the fixed neighbor set of `n` in `O1`. `O5(S)` chooses
the least member of `S`.

`O14(n)` classifies a node from `V2` and `V4` only. The node is `"leader"`
when both sets are empty. Otherwise, the node is `"source"` when its `V2` is
empty. Otherwise, the node is `"sink"` when its `V4` is empty. Otherwise, the
node is `"internal"`. `O14` does not read `V1`.

Initially, `V1` is `TRUE` for every node. `V5` is `"down"` for every node.
`V2` of node `n` holds the neighbors of `n` with a smaller identity. `V4` of
node `n` holds the neighbors of `n` with a larger identity. So every edge
starts oriented from the smaller to the larger identity. `V3` is the empty set
for every node.

## Communication

`O13(s, v)` constructs a down record with sender and value. `O15(s, r, p)`
constructs an up record with sender, yes/no reply, and prune flag. Every
message in `V3` is a record. A down record has the fields `"phase"`, `"sndr"`,
and `"val"`: `"phase"` is `"down"`, `"sndr"` is the sending node, and `"val"`
is the candidate identity. An up record has the fields `"phase"`, `"sndr"`,
`"reply"`, and `"prune"`: `"phase"` is `"up"`, `"sndr"` is the sending node,
`"reply"` is `"yes"` or `"no"`, and `"prune"` is a boolean. `V5` gives each
node the phase `"down"` or `"up"`. `O4` is the union of both record sets. To
send a record to node `m`, add the record to `V3` of `m`. `V3` is a set, so a
send of a record that is already present changes nothing.

## Transitions

Every action takes one node `n`. Every action needs `V1` of `n` to be `TRUE`.
No action is enabled for a node that `O14` classifies as `"leader"`. `A1(n)`
is the disjunction of `A3(n)` and `A2(n)`. `A4(n)` is the disjunction of
`A6(n)` and `A5(n)`. `Next` is the disjunction of `A1(n)` and `A4(n)` over all
nodes `n`.

`A3(n)` is the down step of a source:

- It needs `O14(n) = "source"` and `V5` of `n` equal to `"down"`.
- It sends `O13(n, n)` to every node in `V4` of `n`.
- It sets `V5` of `n` to `"up"`.
- It keeps `V1`, `V2`, and `V4` unchanged. It removes no record from `V3`.

`A2(n)` is the down step of an internal node or a sink:

- It needs `O14(n)` to be `"internal"` or `"sink"`, and `V5` of `n` equal to
  `"down"`.
- Let the down records be all records in `V3` of `n` with phase `"down"`. The
  step needs the set of senders of these down records to equal `V2` of `n`.
- Let `low` be `O5` of the set of values of these down records. The step sends
  `O13(n, low)` to every node in `V4` of `n`.
- It sets `V5` of `n` to `"up"`.
- It keeps `V1`, `V2`, and `V4` unchanged. It removes no record from `V3`.
  The node keeps its down records for the up step.

`A6(n)` is the up step of a source:

- It needs `O14(n) = "source"` and `V5` of `n` equal to `"up"`.
- Let the up records be all records in `V3` of `n` with phase `"up"`. The step
  needs the set of senders of the up records to equal `V4` of `n`.
- Let `no` be the senders of up records with reply `"no"`. Let `cut` be the
  senders of up records with prune flag `TRUE`.
- It removes the up records from `V3` of `n`. It keeps all other records in
  `V3` of `n`. It sends no record.
- It sets `V2` of `n` to `no` minus `cut`.
- It removes the members of `no` and of `cut` from `V4` of `n`.
- It sets `V5` of `n` to `"down"`. It keeps `V1` unchanged.

`A5(n)` is the up step of an internal node or a sink:

- It needs `O14(n)` to be `"internal"` or `"sink"`, and `V5` of `n` equal to
  `"up"`.
- Let the up records, `no`, and `cut` be as in `A6`. The step needs the set
  of senders of the up records to equal `V4` of `n`. For a sink, this
  condition is always true.
- Let the input records be the down records in `V3` of `n` whose sender is in
  `V2` of `n`. Let `vals` be the set of values of the input records. For a
  sender `m` in `V2` of `n`, let `val(m)` be the value of the input record
  from `m`.
- Let `lone` be `TRUE` exactly when `O14(n) = "sink"` and `V2` of `n` has
  exactly one member.
- The step chooses a map `choice` nondeterministically. `choice` maps each value `v` in
  `vals` to one sender in `V2` of `n` whose input record has value `v`.
- The step removes the up records and the input records from `V3` of `n`. It
  keeps all other down records in `V3` of `n`.
- The step sends one up record to every node `m` in `V2` of `n`.
- It sets `V1` of `n` to the negation of `lone`.
- It sets `V5` of `n` to `"down"`.

When `no` is empty, `A5(n)` acts as follows:

- Let `low` be `O5(vals)`.
- The record to `m` is `O15(n, r, p)`. `r` is `"yes"` when `val(m) = low`, and
  `"no"` otherwise. `p` is `TRUE` exactly when `m` differs from
  `choice[val(m)]` or `lone` is `TRUE`.
- `V2` of `n` becomes the empty set when `lone` is `TRUE`. Otherwise, `V2` of
  `n` becomes `{choice[low]}`.
- `V4` of `n` becomes `V4` of `n` minus `cut`, plus `choice[v]` for every
  value `v` in `vals` other than `low`.

When `no` is not empty, `A5(n)` acts as follows:

- The record to `m` is `O15(n, "no", p)`. `p` is `TRUE` exactly when `m`
  differs from `choice[val(m)]`.
- `V2` of `n` becomes `no` minus `cut`.
- `V4` of `n` becomes `V4` of `n` minus `no` and minus `cut`, plus
  `choice[v]` for every value `v` in `vals`.

The minimum identity eventually remains as an isolated leader.

## Faults

No faults.

## Fairness

Weak fairness applies to `Next`.

## Properties

`O12` checks the state domains, graph neighbors, and mailbox consistency.
`O12` also requires at most one pending down record and at most one pending up
record from each sender in each mailbox.
`O7` permits an orientation mismatch only while a negative reply reverses an
edge or a prune reply removes it. `O11` requires the minimum node to be the
leader, all other nodes to be inactive, and all mailboxes to be empty. `O3`
requires eventual `O11`. `O2` says that `Next` is disabled exactly in `O11`.
Diagnostic `O6` says that two distinct sources exist. Diagnostic `O9` says
that a step cannot create a new source.

## Observable Interface

Expose exactly:

- Constants: none
- Variables: `V1`, `V5`, `V2`, `V4`, `V3`
- Actions: `A3(n)`, `A2(n)`, `A1(n)`, `A6(n)`,
  `A5(n)`, `A4(n)`
- Message and classification helpers: `O8(n)`, `O5(S)`, `O14(n)`,
  `O4`, `O13(s, v)`, `O15(s, r, p)`
- Other operators: `O10`, `O1`, `O12`, `Init`, `Next`, `Spec`, `O6`,
  `O7`, `O9`, `O11`, `O3`,
  `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
