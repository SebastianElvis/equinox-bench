# Snapshot-Conflict Key-Value Transactions

## Summary

This task reconstructs the operational snapshot-isolation key-value-store
artifact in the official TLA+ Examples corpus. Transactions atomically capture
a snapshot, read only that frozen image, stage a declared write set, and use a
first-committer-wins missed-write test. Same-key concurrent writers conflict;
disjoint writers may both commit from one old snapshot, preserving the
write-skew behavior that distinguishes snapshot isolation from
serializability.

## Why selected

The task requires an agent to align four interacting views: committed state,
per-transaction snapshots, private staged state, and keys committed after each
snapshot. A model can parse and model-check while still reading current state,
tracking missed reads instead of missed writes, publishing an old snapshot
over unrelated newer values, rejecting disjoint writers, or silently
strengthening snapshot isolation into serializability. Those are semantic
errors rather than syntax errors, and each has a bounded distinguishing
witness.

It also tests restraint: the cited artifact has fair local processes but no
crash or network layer. A faithful reconstruction must not invent distributed
failure semantics merely because the broader benchmark concerns distributed
protocols.

## Key semantic discriminators

- Reads remain tied to the start snapshot after concurrent commits.
- First-committer-wins checks only missed write keys against the declared
  write set.
- Commit updates only declared keys and cannot overwrite unrelated newer
  values with an old snapshot.
- Same-key concurrent writers conflict, while disjoint writers may both
  commit.
- Rejected transactions leave committed storage untouched.
- Fairness is per transaction and does not invent network or fault progress.

## Provenance

The task is an artifact-backed bounded transcription. It preserves the source
snapshot capture, missed-write bookkeeping, atomic publish, and local process
fairness while giving every scored observation an explicit public type.

## References

- Natacha Crooks, Youer Pu, Lorenzo Alvisi, and Allen Clement, “Seeing is
  Believing: A Client-Centric Specification of Database Isolation,” PODC 2017:
  [paper PDF](https://www.cs.cornell.edu/~youerpu/papers/2017-podc-seeing.pdf),
  [DOI](https://doi.org/10.1145/3087801.3087802), and
  [PODC proceedings entry](https://www.podc.org/podc2017/proceedings/).
- TLA+ Examples snapshot key-value-store artifact:
  [directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore),
  [direct operational TLA+ module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/KeyValueStore.tla),
  [direct PlusCal snapshot module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/KVsnap.tla), and
  [client-centric isolation module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/ClientCentric.tla).
- Redistribution terms:
  [repository MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
  and the artifact's
  [BSD-2-Clause license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/LICENSE).

The archived paper and license texts are recorded in `private/SOURCE_AUDIT.md`.

## Scope decisions

- Values are transaction identifiers, matching the executable `KVsnap`
  artifact.
- Each finite identifier executes once; this bounds histories without
  conflating two transactions.
- The source's atomic start snapshot and atomic successful commit are
  preserved. The benchmark does not split them into implementation-specific
  messages or storage writes.
- The operational model includes no faults, replication, time, or network, so
  neither does the task.
- Snapshot isolation is required; serializability is explicitly not required.
