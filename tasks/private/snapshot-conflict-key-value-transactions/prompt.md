# Model

Specify a finite key-value store offering snapshot-isolated transactions.
`Tx` and `Key` are finite nonempty sets. Values are transaction identifiers:
a successful transaction writes its own identifier. `NoValue` is a sentinel
outside `Tx`, used for every initially empty key. Transaction identifiers are
one-shot within this finite model.

The source artifact has no replication, crash, timeout, message, or retry
layer. Do not invent one. Its progress assumption is fair local scheduling of
each finite transaction.

Use these exact public type aliases:

```tla
DBValue == Tx \cup {NoValue}
StoreType == [Key -> DBValue]
Phase == {"ready", "reading", "updating", "checking", "done"}
Outcome == {"none", "committed", "aborted"}
ReadMap == [Key -> SUBSET DBValue]
```

# State

`store` is the current committed map `[Key -> Tx \cup {NoValue}]`. `active` is
the set of transactions that started but have not reached a terminal outcome.

For every transaction expose:

- exact phase `"ready"`, `"reading"`, `"updating"`, `"checking"`, or `"done"`;
- a full `snapshot` store image captured at start;
- nonempty `readKeys` and `writeKeys`;
- `readValues`, exactly `[Key -> SUBSET (Tx \cup {NoValue})]`, empty for keys
  outside the read set and the singleton snapshot value for keys inside it;
- a full private `staged` store image;
- `missed`, the keys committed by other transactions after this snapshot was
  captured; and
- exact outcome `"none"`, `"committed"`, or `"aborted"`.

Initially `store`, every snapshot, and every staged image map each key to
`NoValue`. All transactions are ready, inactive, have empty access sets,
empty read observations and missed sets, and outcome `"none"`.

# Transitions

`Start(t, reads, writes)` applies only to a ready declared transaction.
`reads` and `writes` must each be nonempty subsets of `Key`. Atomically add
`t` to `active`, freeze the current whole `store` in `snapshot[t]`, record
both access sets, reset its observations and missed set, copy the snapshot to
its private staged image, and enter `"reading"`.

`ReadSnapshot(t)` runs once in `"reading"`. For every declared read key it
records the singleton value from `snapshot[t]`, not the current store; all
other entries remain empty. It then enters `"updating"`.

`StageWrites(t)` runs once in `"updating"`. Starting from the frozen snapshot,
it installs value `t` on every key in `writeKeys[t]`, preserves every other
snapshot value, and enters `"checking"`.

`Commit(t)` is one atomic first-committer-wins step. It is enabled in
`"checking"` exactly when `missed[t]` has no key in common with
`writeKeys[t]`. It publishes the staged values only on the declared write
keys, preserving the current committed value on all other keys. It removes
`t` from `active`, sets its outcome to `"committed"`, and becomes `"done"`.
For every other transaction that remains active after this removal, atomically
union the committed write set into that transaction's `missed` set. Do not
mark inactive or completed transactions.

`Abort(t)` is enabled in `"checking"` exactly when `missed[t]` overlaps
`writeKeys[t]`. It removes `t` from `active`, sets outcome `"aborted"`, and
becomes `"done"` without changing `store`, snapshots, observations, staged
images, access sets, or missed sets.

The conflict rule concerns write-write overlap only. A key written since a
snapshot but absent from this transaction's write set does not force abort.
Consequently, two transactions that read one old snapshot and write disjoint
keys may both commit: snapshot isolation intentionally permits the classic
write-skew shape and is not serializability.

# Fairness and properties

`Next` is the disjunction of the five actions over declared transactions.
`Spec` gives weak fairness to the complete next-step family of every
transaction. There is no fairness for any nonexistent fault or network
action. `Liveness` requires that eventually every finite transaction reaches
phase `"done"`.

`TypeOK` checks every exact domain above. `Safety` includes `TypeOK`, equates
`active` with precisely the three nonterminal post-start phases, relates
terminal phase to outcome, preserves singleton snapshot reads after the read
phase, and preserves the exact staged image after the update phase.
`StateConstraint` imposes no extra semantic restriction. `Symmetry` may
permute transaction identifiers and keys while preserving the declared
constants.

# Observable interface

Expose exactly these variables:

`store`, `active`, `phase`, `snapshot`, `readKeys`, `writeKeys`, `readValues`,
`staged`, `missed`, and `outcome`.

The aliases, quoted string enumerations, and nested map/set types stated above
are part of the observable API. Hidden checks select no undeclared auxiliary
field.

Expose exactly these parameterized actions:

`Start(t, reads, writes)`, `ReadSnapshot(t)`, `StageWrites(t)`, `Commit(t)`,
and `Abort(t)`.

Also define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`,
`StateConstraint`, and `Symmetry`.

# Deliverables

Submit module `Solution` in `Solution.tla`, a `Solution.cfg`, optional helper
modules, and `submission.json`. Direct TLA+ and translated PlusCal are both
accepted if the generated module exposes this exact API.
