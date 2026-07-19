# Versioned range traversal with address reuse

## Summary

An ordered lock-free list supports updates and range snapshots while removed
nodes remain reachable through immutable history links. Reclaimed addresses
carry new birth epochs, so readers validate direct and history dereferences
and roll back to operation-specific checkpoints.

## Why selected

This composes update linearization, helping, physical deletion, multiversion
traversal, and reclamation. A model can pass ordinary set tests while returning
a mixed-time range, following a reused address, deleting at the mark rather
than trim, or losing remover identity on rollback.

## Key semantic discriminators

Trim copies the first unmarked successor and points the copy's immutable prior
link to the removed history. A range follows prior links until timestamps are
no newer than its snapshot. Helpers may install timestamps. Direct next links
and immutable prior links use different VBR validation inequalities. A
post-mark rollback retains the remover's checkpoint; all other rollback starts
the operation again.

## Provenance

The task is independently authored from Algorithms 1 and 2 and Sections
3.1–3.3 of the cited paper, cross-checked against the pinned author artifact.
No artifact source is redistributed because its repository has no license
grant at the audited revision.

## Safety-only scope and starvation caveat

Section 3.3 describes a range that can repeatedly encounter a reallocated
prior target and roll back. Refreshing the local timestamp is presented as
reducing the probability of this behavior, not eliminating it. A networkless
TLC exploration reproduced the loop: a trim copy stamped at 4 points to an
address reused at a newer birth epoch, while rollback repeatedly refreshes the
query to `globalTS-1 = 3`. The copy stays too new and prior validation keeps
failing. Version 1 therefore scores safety, linearizability, reclamation, and
rollback reachability only; it makes no universal liveness claim.

## References

- [OPODIS 2022 paper](https://doi.org/10.4230/LIPIcs.OPODIS.2022.5)
- [arXiv](https://arxiv.org/abs/2210.17086)
- [Author artifact at audited revision](https://github.com/galisheffi/EEMARQ/tree/eb016e508308384b62fb2b071ed1dd8d88386169)
