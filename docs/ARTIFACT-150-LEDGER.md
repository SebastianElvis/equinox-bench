# Artifact-First Route to 150 Tasks

## Purpose

The machine-readable sourcing plan is
[`registry/artifact-import-ledger.yaml`](../registry/artifact-import-ledger.yaml).
It fixes all 150 task slots before ingestion while preserving the benchmark's
original domain and category quotas. The ledger is a capacity plan, not evidence
that 150 tasks are already admissible.

## Fixed allocation

| Domain | Category | Slots |
|---|---|---:|
| Distributed | Consensus and state-machine replication | 20 |
| Distributed | Byzantine agreement and broadcast | 12 |
| Distributed | Election, membership, clocks, snapshots, termination | 20 |
| Distributed | Transactions, storage, replication, consistency | 22 |
| Distributed | Reconfiguration, topology, coordination | 16 |
| Concurrent | Mutual exclusion and locks | 14 |
| Concurrent | Concurrent data structures | 14 |
| Concurrent | Scheduling, work stealing, barriers | 8 |
| Concurrent | Memory reclamation | 8 |
| Concurrent | Persistent and recoverable concurrency | 6 |
| Concurrent | Weak memory | 6 |
| Concurrent | Concurrent transactions and miscellaneous | 4 |
| **Total** | **Distributed 90 / concurrent 60** | **150** |

## Breadth-first import strategy

The fastest credible construction path is to ingest shallowly across many
time-tested repositories before doing expensive prompt hardening:

1. Import directly executable roots from the official TLA+ Examples corpus.
2. Import production-associated roots from Microsoft CCF, MongoDB, TiKV,
   DFINITY, CometBFT, ZooKeeper, etcd, Azure Cosmos DB, and the mature
   Vanlightly protocol repositories.
3. Fill shared-memory slots from the Examples corpus, `lemmy/BlockingQueue`,
   `lorin/tla-prophecy`, `lorin/tla-linearizability`, and audited historical
   bug/fix artifacts.
4. Run a cheap smoke evaluation as soon as each category has representative
   tasks. Run the first full frontier evaluation once all 150 slots have an
   executable upstream root and minimally derived prompt.
5. If frontier pass@1 exceeds 40%, replace solved slots with harder upstream
   roots or upstream refinement levels from the same category. Do not change
   quotas and do not invent new protocol semantics.

This staging separates two questions: first, whether a broad artifact-derived
benchmark can be assembled quickly; second, whether its measured difficulty is
high enough.

## What a ledger status means

- `verified_root`: the research audit already identified the executable family.
  A pinned revision and file-hash audit are still required before admission.
- `candidate_path_unverified`: a mature repository has plausible capacity, but
  the exact module/configuration and independent task identity must be checked.
- `candidate_non_tla_crosscheck`: a mature mechanized artifact can support
  semantic validation, but cannot itself satisfy the upstream-TLA requirement.
- `shortage_unverified`: the category has a named search location but no
  confirmed independent executable root yet.
- `shortage_no_upstream_tla`: the cited project is mature, but the current
  evidence has no reusable upstream TLA+/PlusCal oracle. This slot must be
  replaced by a real upstream TLA artifact; benchmark-authored translation is
  not allowed.

The initial ledger contains 15 previously identified roots, 99 plausible
repository/path candidates, 25 explicitly unverified shortage slots, ten
slots for which the currently cited artifact has no upstream TLA+, and one
non-TLA mechanized cross-check candidate. Thus 150/150 allocation slots exist,
but only 15 are at the strongest current sourcing status; none bypasses the
full admission rule below.

## Admission rule

A slot is admitted only when all of the following are recorded:

- exact upstream repository, immutable revision, and module/configuration paths;
- file-level license and redistribution decision;
- evidence that the root is executable under the pinned evaluator;
- an upstream prose source sufficient to author the NL prompt without reading
  protocol semantics out of TLA+ comments;
- a declaration of task independence (separate lineage, upstream version,
  historical bug/fix pair, or genuine upstream refinement level);
- cryptographic hashes of upstream files and any mechanical transformation;
- a short task document explaining the protocol, source, and selection reason.

Configurations alone do not create independent tasks. Neither do paraphrases,
benchmark-authored semantic variants, or benchmark-authored translations from a
different proof language.

## Current capacity risk

The distributed side has enough plausible mature capacity to fill most or all
90 slots rapidly, although many exact roots remain to be audited. The principal
shortages are memory reclamation, persistent/recoverable concurrency, weak
memory, and concurrent transactions. The ledger intentionally exposes these
gaps instead of silently filling them with hand-written TLA+.

Therefore, “150 filled” should mean 150 ledger slots immediately, then 150
minimal executable task packages after ingestion. It must not be reported as
150 admitted benchmark tasks until every placeholder and shortage status is
eliminated.
