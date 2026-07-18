# Curator Fact Sheet

## Source-faithful core

- `Start` corresponds to `START`/`OpenTx`: capture the whole store before any
  transaction-local processing.
- `ReadSnapshot` and `StageWrites` correspond to the artifact's `READ` and
  `UPDATE` labels.
- `Commit` preserves the atomic first-committer-wins check and publish step.
- `missed` is updated for transactions that remain active after a successful
  commit.
- `Abort` is the explicit terminal form of the artifact's rejected commit /
  rollback behavior and never changes committed storage.

## Isolation discriminators

1. Reads use the frozen snapshot, never the current store.
2. Conflict detection is `missed[t] \cap writeKeys[t]`, not read-write
   overlap and not any missed key.
3. Commit publishes only declared write keys, so an old snapshot cannot
   overwrite unrelated newer values.
4. Same-key concurrent writers cannot both commit.
5. Disjoint writers may both commit, including a write-skew shape.
6. A successful commit marks its write keys for every other still-active
   transaction.

## Progress and faults

The artifact assumes fair local transaction processes. There are no source
faults, network messages, replica crashes, or timing assumptions.
