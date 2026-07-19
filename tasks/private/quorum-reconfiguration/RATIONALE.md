# Epoch-fenced quorum reconfiguration

## Summary

A two-stage quorum protocol recovers prior accepted state from an old
configuration, writes a selected value to a pending configuration, and then
atomically installs the new epoch and membership despite crash-recovery
failures with persistent accepted state.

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

This is an expert-designed, paper-informed CC BY 4.0 task in the
epoch-fenced quorum-reconfiguration lineage. The old-configuration recovery
and new-configuration activation boundary is motivated by Vertical Paxos.
The benchmark oracle is a new finite abstraction: it does not claim to be an
executable transcription of either Vertical Paxos algorithm, and it adds an
explicit crash-recovery persistent-state model for evaluation.

## References

- [Lamport, Malkhi, and Zhou, “Vertical Paxos and Primary-Backup Replication,” PODC 2009](https://lamport.azurewebsites.net/pubs/vertical-paxos.pdf)
- [DOI: 10.1145/1582716.1582783](https://doi.org/10.1145/1582716.1582783)

## Review status

The public contract, source relationship, finite oracle, 40-trace corpus,
candidate-property counterfactuals, and five fairness/lasso cases are
machine-audited. Direct TLA+ and independently authored PlusCal goldens pass
the same evaluator gates. All 12 retained mutants have machine-generated
distinguishing evidence. Blind reconstruction, lexical leakage review,
adjudication, and release signoff remain pending.
