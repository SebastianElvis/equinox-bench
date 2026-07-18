# Epoch-fenced quorum reconfiguration

## Summary

A two-stage quorum protocol recovers prior accepted state from an old
configuration, writes a selected value to a pending configuration, and then
atomically installs the new epoch and membership despite crash-stop failures.

## Why selected

Reconfiguration composes consensus-like value preservation with membership
change, persistent state, recovery, and intersecting quorums. This makes it a
strong test of behavioral formalization rather than surface-level familiarity
with a famous protocol name.

## Key semantic discriminators

Old-quorum recovery must select the highest accepted epoch; new acknowledgments
must come from the pending membership; epochs must increase; crashes preserve
accepted state; and a commit requires the correct new quorum. Many near-miss
models remain type-correct and model-checkable while violating one of these
cross-phase obligations.

## Provenance

This is a newly authored CC BY 4.0 task in the epoch-fenced quorum
reconfiguration lineage. Its oracle and distinguishing evidence are original
Apache-2.0 benchmark artifacts and require independent source/model review
before release.

## References

- [Lamport, Malkhi, and Zhou, Vertical Paxos](https://lamport.azurewebsites.net/pubs/vertical-paxos.pdf)
