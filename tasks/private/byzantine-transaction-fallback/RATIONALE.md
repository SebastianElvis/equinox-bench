# Byzantine transaction fallback

## Summary

This task asks an agent to formalize a bounded, leaderless Byzantine transaction
commit protocol. Replica votes first support a one-round fast decision or a
tentative slow decision. Slow decisions become durable at one logging shard.
If an owner stalls or equivocates, another correct client probes that shard,
fast-forwards consistent state, or runs a transaction-local fallback election
whose leader must reconcile earlier decisions before writeback.

The benchmark scope deliberately isolates Basil's prepare, durable-decision,
writeback, and fallback-recovery mechanisms. It does not model key/value reads,
MVTSO version validation, signatures as byte strings, batching, clocks, or
performance optimizations.

## Key semantic discriminators

The task preserves the source protocol's asymmetrical fast and slow vote
thresholds, the `5f+1` replication rule, bounded replica equivocation, durable
logging at one shard, client-driven recovery, transaction-local fallback
views, election quorums, majority reconciliation, certificate writeback, and
partial-synchrony progress. The count abstraction retains the quorum
intersections relevant to these mechanisms while omitting concrete signatures
and replica identities.

## Why selected

The task combines asymmetric commit and abort thresholds, bounded Byzantine
equivocation, cross-shard aggregation, an optional durability round, stalled
owners, divergent recovery evidence, transaction-local views, leader election,
decision reconciliation, and partial-synchrony liveness. Small guard or quorum
errors often remain executable but create conflicting certificates or let
fallback overwrite a durable decision. This makes the lineage substantially
harder than ordinary two-phase commit while remaining finitely exhaustive.

## Provenance

The oracle is newly authored from the pinned paper and implementation. It is
not a translation of a public TLA+ module. The paper retains publisher/author
copyright; the directly linked prototype artifact is MIT licensed. Newly
authored benchmark prose follows the repository's CC BY 4.0 policy, and the
oracle and evidence code follow its Apache-2.0 policy.

## References

- Paper: Florian Suri-Payer et al., “Basil: Breaking up BFT with ACID
  (transactions),” SOSP 2021,
  [DOI](https://doi.org/10.1145/3477132.3483552) and
  [arXiv](https://arxiv.org/abs/2109.12443).
- Evaluated SOSP artifact:
  [GitHub](https://github.com/fsuri/SOSP21_artifact_eval/tree/e85b57db6cc0272502ab3dab7af0529f29016599).
- Independent artifact evaluation record:
  [SOSP 2021 artifact summary](https://sysartifacts.github.io/sosp2021/summaries/basil).
- Artifact license: [MIT notice at the pinned revision](https://github.com/fsuri/SOSP21_artifact_eval/blob/e85b57db6cc0272502ab3dab7af0529f29016599/LICENSE).

The pinned artifact directly contains the paper and prototype. The archived
paper retains its publisher/author copyright. The adjacent archived MIT notice
governs the artifact; the newly authored prompt, oracle, traces, and mutants use
the benchmark repository's stated licenses.

## Review status

The task still requires independent source/model review, adjudicator signoff,
blind reconstruction, and final lexical leakage audit.
