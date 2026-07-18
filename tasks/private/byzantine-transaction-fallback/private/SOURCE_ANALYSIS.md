# Source analysis: Basil transaction recovery

## Metadata

- Title: *Basil: Breaking up BFT with ACID (transactions)*
- Authors: Florian Suri-Payer, Matthew Burke, Zheng Wang, Yunhao Zhang,
  Lorenzo Alvisi, and Natacha Crooks
- Venue/year: SOSP 2021
- DOI: <https://doi.org/10.1145/3477132.3483552>
- Preprint: <https://arxiv.org/abs/2109.12443>
- Evaluated artifact:
  <https://github.com/fsuri/SOSP21_artifact_eval/tree/e85b57db6cc0272502ab3dab7af0529f29016599>
- Artifact evaluation:
  <https://sysartifacts.github.io/sosp2021/summaries/basil>
- Artifact license: MIT

## Problem and system model

Basil is a client-driven, leaderless, sharded transactional key-value store.
It integrates optimistic concurrency control, replication, atomic commit, and
per-transaction recovery in the Byzantine model. Each shard has `n = 5f + 1`
replicas and at most `f` faulty replicas. Arbitrarily many clients may be
faulty. A static Byzantine adversary may coordinate faulty parties but cannot
break authentication. Safety is asynchronous; liveness relies on partial
synchrony and a correct interested client.

The paper's transaction path has execution, prepare, and asynchronous
writeback. During prepare, replica replies support asymmetric fast and slow
commit/abort cases. Slow decisions are made durable at a logging shard. A
client that encounters consistent recovery replies can fast-forward the
original path. Divergent replies trigger a transaction-local fallback view and
leader election. The elected leader reconciles logged evidence rather than
choosing an unconstrained outcome.

## Source claims

The two central paper statements are:

1. “Basil maintains Byz-serializability.”
2. “Basil maintains Byzantine independence in the absence of a strong network
   adversary.”

The fallback appendix further argues that fallback preserves both properties,
that a correct interested client can reconcile replica views, and that under a
sufficiently long synchronous interval it eventually obtains a commit or abort
certificate.

The safety proof uses quorum intersections, immutable correct-replica votes,
certificate exclusivity, and majority reconciliation across fallback views.
The liveness proof uses exponentially increasing timeouts, non-skipping
round-robin views, eventual election of a correct leader, and continued
participation by a correct interested client.

## Benchmark extraction

The oracle is a new bounded abstraction of prepare aggregation, durable
logging, recovery, fallback, and writeback:

- authenticated replica messages become counts;
- the exact `5f+1`, `3f+1`, `f+1`, and `n-f` thresholds are retained;
- the count sum permits at most `f` Byzantine equivocations;
- all transactions touch the finite shard set;
- one logging shard is abstracted because only its decision evidence matters;
- recovery preserves consistent replies or invokes fallback on divergence;
- a fallback proposal preserves an existing certificate, otherwise using the
  majority of logged decisions, with abort as the deterministic tie-break;
- weak fairness represents reliable post-GST progress and interested-client
  retries.

The task does not claim to model the full system. It excludes MVTSO reads and
writes, timestamp bounds, dependency retrieval, cryptographic encodings,
batching, physical replica identities, leader rotation arithmetic, denial of
service, and performance.

## Risks and review points

- The count abstraction must be checked against the paper's quorum-intersection
  arguments; it deliberately omits which correct replica supplied each vote.
- The deterministic abort tie-break is a finite operational choice consistent
  with requiring a previously client-proposed decision, not a paper claim that
  every implementation uses that tie-break.
- `MaxView` bounds the recovery search. Temporal claims concern all executions
  inside that finite scope, not unbounded view arithmetic.
- The artifact README notes that the prototype omits explicit exponential
  timeout machinery needed for theoretical partial-synchrony liveness. The
  benchmark follows the paper's protocol argument, not merely the executable
  prototype.

Independent source/model review, adjudication, and blind reconstruction remain
required before publication.
