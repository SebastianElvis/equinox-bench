# Artifact-first dataset strategy

Date: 2026-07-20

## Decision

TLA-AgentBench will no longer scale by independently writing protocol
transition systems. Every scored oracle must be grounded in an executable
TLA+/PlusCal specification authored and maintained outside this benchmark.

The benchmark may add only:

- a mechanically generated module namespace and observable wrapper;
- finite TLC configurations when the upstream project supplies another model
  checker or no runnable configuration;
- hidden properties obtained from upstream invariants, assertions, bug
  reports, refinement relations, or executable histories;
- mechanically generated mutants;
- a structured natural-language prompt derived from an upstream paper,
  design document, README, RFC, implementation documentation, or issue.

Curators may not invent or repair protocol transitions. If an upstream model
does not execute or lacks enough operational detail, it is rejected rather
than completed by benchmark authors.

## Why this is sustainable

The unit of curation becomes an existing, reviewed specification root plus its
dependency closure, documentation, configurations, and properties. Curation
is then dominated by provenance, packaging, bounded execution, prompt
derivation, and hidden-test generation instead of protocol reimplementation.

This also improves construct validity. The hidden oracle represents another
project's time-tested design artifact, not one benchmark curator's
interpretation of a paper.

## Verified source landscape

Counts below were measured from pinned primary repositories on 2026-07-20.
Yield estimates count defensible semantic roots, not raw `.tla` files.

| Source | License | Executable material | Conservative task yield | Use |
|---|---|---:|---:|---|
| [TLA+ Examples](https://github.com/tlaplus/Examples) at `47b0e2cc...` | MIT | 408 TLA, 226 CFG, 79 manifests; 77 directories have both TLA and CFG | 55–75 | Main breadth source; manifest-first ingestion |
| [Microsoft CCF](https://github.com/microsoft/CCF/tree/main/tla) | Apache-2.0 | 22 TLA, 16 CFG; consensus, consistency, disaster recovery; CI and trace validation | 8–12 | High-value private industrial tasks |
| [MongoDB](https://github.com/mongodb/mongo/tree/master/src/mongo/tla_plus) | Per-file audit required; several specs carry CC BY 3.0 | 17 TLA, 8 CFG; replication, reconfiguration, sharding, transactions, concurrency | 8–12 | Pin and admit only files with explicit reusable terms |
| [DFINITY formal models](https://github.com/dfinity/formal-models) | Apache-2.0 | 42 TLA, 23 CFG across about 11 domains | 8–12 | Private industrial tasks |
| [PingCAP/TiKV TLA+](https://github.com/pingcap/tla-plus) at `8ae629d...` | Apache-2.0 | 23 TLA, 18 CFG; transactions, Percolator, timestamps, Raft merge | 7–10 | Private storage and transaction tasks |
| [Kafka TLA+ suite](https://github.com/Vanlightly/kafka-tlaplus) at `823615e...` | MIT | 29 TLA, 9 CFG; KRaft, KIPs, group protocol, transactions | 6–9 | Private protocol-version tasks |
| [Raft/VSR suites](https://github.com/Vanlightly) | MIT | Raft 10 TLA/9 CFG; VSR 8 TLA/5 CFG | 4–7 | Deduplicate against official Raft lineages |
| [Apache ZooKeeper specifications](https://github.com/apache/zookeeper/tree/master/zookeeper-specifications) | Apache-2.0 | Zab, system-level ZooKeeper, leader election, prose and known-bug records | 2–3 | Source-grounded protocol/system tasks |
| [etcd Raft](https://github.com/etcd-io/raft/tree/main/tla) | Apache-2.0 | 3 TLA, 3 CFG with implementation trace validation | 2–3 | Official implementation-linked tasks |
| [CometBFT](https://github.com/cometbft/cometbft) | Apache-2.0 | 59 TLA plus extensive normative prose; Apalache-oriented | 5–7 | Build TLC configs mechanically and cross-check |
| [Azure Cosmos TLA+](https://github.com/Azure/azure-cosmos-tla) | MIT | 3 TLA and extensive prose/PDFs, no CFG | 3–5 | Consistency-property tasks after executable audit |
| [SysMoBench](https://github.com/specula-org/SysMoBench) at `4751133...` | Apache-2.0 | 11 systems with prompts, traces, templates, and evaluation harnesses | 8–11 source lineages | Reuse upstream systems and trace methodology, not public benchmark prompts |
| [BlockingQueue history](https://github.com/lemmy/BlockingQueue) | MIT | 18 TLA, 9 CFG; 42 commits deliberately introduce concepts progressively | 3–5 | Upstream historical semantic versions |
| [TLA prophecy examples](https://github.com/lorin/tla-prophecy) | Apache-2.0 | Herlihy–Wing and related queue/refinement specs with configs and 256 commits | 4–6 | Hard shared-memory/refinement tasks |
| [aiorwlock](https://github.com/aio-libs/aiorwlock/tree/master/spec) | Apache-2.0 | Production RWLock TLA and CFG plus implementation docs | 1–2 | Implementation-linked concurrency |
| [Ubisoft task scheduler](https://github.com/ubisoft/task-scheduler/tree/main/tla) | MIT | Scheduler and queue TLA/CFG plus documentation | 2 | Scheduling/concurrency |
| [Synchronous TLA benchmarks](https://github.com/istoilkovska/synchronous-tla-benchmarks) | Apache-2.0 text | 22 TLA across six algorithms/refinement levels, no CFG | 6 | Paper-backed synchronous protocols |
| [Learn TLA+](https://github.com/hwayne/learntla-v2) | CC BY 4.0 | 139 TLA with paired explanatory chapters | 12–18 | Public development and anchors |
| [TLA+ exercises](https://github.com/hwayne/tlaplus-exercises) | MIT | 14 TLA, 4 CFG, explicit exercises/solutions | 8–10 | Public development only |

GitHub's repository search currently indexes roughly 1,415 repositories whose
dominant language is TLA. Among the top 100 results, 97 are non-fork and
unarchived, 52 report a permissive license, and 47 were pushed since 2024.
This long tail must be mined with strict license, configuration,
documentation, execution, and lineage-deduplication gates.

## Existing datasets

- [FormaLLM](https://github.com/LUC-AI4FM/FormaLLM) contains 205 modules
  extracted from TLA+ Examples. It is useful ingestion tooling and a
  contamination fingerprint, but contributes no new lineages.
- [FM-Alpaca](https://huggingface.co/datasets/fm-universe/FM-alpaca) and
  [FM-Bench](https://huggingface.co/datasets/fm-universe/FM-bench) contain TLA
  slices derived mainly from TLA+ Examples. Their distilled prompts must not be
  reused for private tasks.
- [phanerozoic/TLA-Plus](https://huggingface.co/datasets/phanerozoic/TLA-Plus)
  provides a structured declaration/dependency index for the 408 Examples
  files but no new semantic roots.
- SysMoBench contributes implementation traces and conformance machinery, but
  its public prompts are too contaminated for direct reuse as private tasks.

## Ingestion pipeline

The first pass is deliberately breadth-first. It fills the 150 preallocated
domain/category slots using a fast admission bar, then runs frontier models
before expensive hidden-test curation. The fast bar requires a reusable
license, pinned upstream executable root, documentation sufficient for an NL
prompt, one bounded successful execution, a rationale, and lineage
deduplication. Full transform attestation, trace suites, mutants, liveness
counterfactuals, and expert review follow calibration.

1. Discover repositories through the curated list and GitHub API.
2. Reject forks, mirrors, generated LLM specs, missing licenses, and isolated
   snippets without stable documentation.
3. Pin repository, commit, root module, dependency closure, configuration,
   license, and upstream prose.
4. Classify semantic roots; helper, model-check, and refinement modules do not
   automatically become independent tasks.
5. Reproduce upstream SANY/TLC/Apalache/TLAPS evidence before adaptation.
6. Generate a benchmark namespace and opaque observable aliases
   mechanically. The upstream transition relation remains byte-identical.
7. Derive the prompt from upstream prose under a recorded source-to-sentence
   mapping. Do not derive it from TLA comments or identifiers.
8. Derive positive traces from the upstream oracle and negative cases from
   upstream bugs, assertions, refinement failures, historical fixes, and
   mechanical mutants.
9. Run lexical/source-name leakage checks.
10. Mark the task `breadth_ready` after direct bounded execution and package
    validation; mark it `release_ready` only after upstream replay, wrapped
    replay, trace parity, and pinned-Docker parity all pass.

## Task identity and variants

A distinct lineage requires a different upstream operational algorithm.
Multiple files, configurations, or refinements of one algorithm do not create
new lineages.

A non-lineage variant is allowed only when it already exists upstream as:

- a historical semantic commit;
- a documented protocol version or KIP/RFC;
- a correct/buggy pair retained by the project;
- a refinement level with a materially different transition boundary;
- an upstream fault, delivery, fairness, or consistency-mode model.

Benchmark authors will no longer invent semantic variants.

## Contamination control

Public oracles are unavoidable under an artifact-first policy. Private tasks
therefore use:

- obscure and industrial sources in addition to canonical examples;
- opaque task IDs and mechanically generated observable aliases;
- prompts derived independently from prose rather than TLA comments;
- no protocol title, repository, authors, DOI, module names, or distinctive
  identifiers in agent-visible material;
- offline evaluation and hidden source/path metadata;
- lexical matching against public specs and papers;
- hidden properties, traces, configs, and upstream bug/fix distinctions.

Canonical teaching corpora are reserved primarily for public development and
anchor tasks.

## Capacity conclusion

The verified named sources provide roughly 100 defensible roots before the
GitHub long tail is fully audited. The construction target is nevertheless
fixed at 150 executable artifact-derived tasks for the breadth pass, with the
90/60 domain mix and exact category quotas preserved. Unverified ledger slots
are explicit gaps, not fake completed tasks. The first complete frontier
evaluation runs as soon as all 150 packages meet the fast bar. If either named
model reaches 40%, solved strata are replaced with harder upstream artifacts
or upstream semantic versions. Curator-written models and cosmetic
helper/configuration duplication remain prohibited.
