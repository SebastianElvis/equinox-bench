# Related work: AI-generated formal specifications

This directory contains the papers and technical reports retained for the initial
survey of benchmarks for AI agents that write TLA+ specifications.

The collection was assembled on 2026-07-17. It intentionally includes both
direct TLA+ work and adjacent benchmarks whose evaluation methods are useful for
measuring semantic faithfulness, completeness, compositionality, and resistance
to vacuous solutions.

## Direct TLA+ and system-modeling work

| Work | Venue/status | Why it matters | Local copy |
|---|---|---|---|
| [Can LLMs Write Correct TLA+ Specifications?](https://arxiv.org/abs/2606.05792) | Preprint, 2026 | Natural-language-to-TLA+ baseline over 205 collected specs; separates SANY and TLC success. | [PDF](2606.05792-formallm-tla-generation.pdf) |
| [TLA-Prover](https://arxiv.org/abs/2606.06133) | Preprint, 2026 | Adds verifier-guided training and a mutation-sensitive “Diamond” tier intended to reject tautological invariants. | [PDF](2606.06133-tla-prover.pdf) |
| [SysMoBench](https://arxiv.org/abs/2509.23130) | ICLR 2026 | Generates TLA+ models for real concurrent/distributed implementations and evaluates syntax, execution, trace conformance, and invariants. | [PDF](2509.23130-sysmobench.pdf) |
| [Can Large Language Models Model Programs Formally? (Model-Bench)](https://arxiv.org/abs/2604.01851) | Preprint / withdrawn ICLR 2026 submission | Translates 400 Python programs into TLA+ and compares reachable states to oracle models. | [PDF](2604.01851-model-bench.pdf) |
| [From Informal to Formal (FM-Bench)](https://aclanthology.org/2025.acl-long.1310/) | ACL 2025 | Multi-language benchmark with 57 TLA+ proofs and 118 TLA+ proof segments in its test split. | [PDF](2501.16207-fm-bench.pdf) |

## Formal-specification and verified-code benchmarks

| Work | Venue/status | Why it matters | Local copy |
|---|---|---|---|
| [OSVBench](https://arxiv.org/abs/2504.20964) | AAAI 2026 | 245 long-context kernel specification tasks; scores generated specs by whether they distinguish correct and bug-injected implementations like the oracle spec. | [PDF](2504.20964-osvbench.pdf) |
| [DafnyCOMP](https://arxiv.org/abs/2509.23061) | ICLR 2026 | 300 multi-function tasks; exposes catastrophic failure in cross-component specification reasoning. | [PDF](2509.23061-dafnycomp.pdf) |
| [CLEVER](https://arxiv.org/abs/2505.13938) | AI4Math@ICML 2025 / preprint | 161 hand-curated Lean tasks with explicit specification equivalence and anti-vacuity design. | [PDF](2505.13938-clever.pdf) |
| [Evaluating LLM-driven User-Intent Formalization](https://arxiv.org/abs/2406.09757) | FMCAD 2024 | Proposes symbolic testing to judge whether rich Dafny specifications match user intent. | [PDF](2406.09757-user-intent-formalization.pdf) |
| [DafnyBench](https://arxiv.org/abs/2406.08467) | TMLR 2025 | 782 Dafny programs for annotation/proof-hint generation with verifier feedback. | [PDF](2406.08467-dafnybench.pdf) |
| [SpecGen](https://arxiv.org/abs/2401.08807) | ICSE 2025 | Iterative Java specification generation using verifier feedback and specification mutation. | [PDF](2401.08807-specgen.pdf) |
| [FormalBench](https://arxiv.org/abs/2503.04779) | ACL 2025 | Measures consistency through deductive verification and completeness through mutation analysis. | [PDF](2503.04779-formalbench.pdf) |
| [Automatic Generation of Formal Specification and Verification Annotations Using LLMs and Test Oracles](https://arxiv.org/abs/2601.12845) | Preprint, 2026 | Introduces TESTDAFNY110 and statically checked test assertions as specification oracles; its 98.2% repair@8 result also illustrates how quickly small verifier-guided suites can saturate. | [PDF](2601.12845-dafny-test-oracles.pdf) |
| [VeriAct](https://arxiv.org/abs/2604.00280) | Preprint, 2026 | Agentic JML synthesis with a symbolic Spec-Harness that scores pre/postcondition correctness and completeness separately from verifier acceptance. | [PDF](2604.00280-veriact.pdf) |
| [SpecSyn](https://arxiv.org/abs/2604.21570) | Preprint, 2026 | Uses non-equivalent program mutations and variant discrimination to strengthen specifications for real C repositories. | [PDF](2604.21570-specsyn.pdf) |
| [Talk is Cheap, Logic is Hard](https://arxiv.org/abs/2603.17193) | Preprint, 2026 | Evaluates postcondition formalization and emphasizes positive/negative behavioral tests. | [PDF](2603.17193-talk-is-cheap-logic-is-hard.pdf) |
| [How Powerful Are LLMs in Generating Formal Program Specifications? (COINS)](https://openreview.net/forum?id=41zGzIEpQd) | ICML 2026 | Uses trusted positive and mutation-derived negative cases, discharged as Rocq proof obligations, to separate spec quality from full equivalence-proof difficulty. | [PDF](icml2026-coins-formal-spec-generation.pdf) |

## Natural-language requirements to temporal logic

| Work | Venue/status | Why it matters | Local copy |
|---|---|---|---|
| [Formal Specifications from Natural Language](https://arxiv.org/abs/2206.01962) | ICLR 2023 submission | Studies semantic generalization from natural language to regex, FOL, and LTL. | [PDF](2206.01962-formal-specifications-from-natural-language.pdf) |
| [Guiding LLM Temporal Logic Generation with Explicit Separation of Data and Control](https://arxiv.org/abs/2406.07400) | Technical report, 2024 | Provides a temporal-logic generation benchmark and shows that explicit data/control separation helps. | [PDF](2406.07400-temporal-logic-data-control.pdf) |
| [NL2TL](https://arxiv.org/abs/2305.07766) | Technical report, 2023 | Provides 28K natural-language/temporal-logic pairs across multiple domains. | [PDF](2305.07766-nl2tl.pdf) |
| [Lang2LTL](https://arxiv.org/abs/2302.11649) | CoRL 2023 | Tests compositional temporal-command grounding and multiple out-of-distribution generalization modes. | [PDF](2302.11649-lang2ltl.pdf) |
| [An Evaluation of Requirements Modeling for Cyber-Physical Systems via LLMs](https://arxiv.org/abs/2408.02450) | Technical report, 2024 | Evaluates seven LLMs on requirements-modeling tasks for CPS. | [PDF](2408.02450-cps-requirements-modeling.pdf) |
| [ARTEMIS: Automating Requirements Formalization](https://doi.org/10.1145/3744916.3787815) | ICSE 2026 | Uses multiple plausible interpretations and low-complexity distinguishing traces to validate NL-to-temporal-logic translations. | [PDF](icse2026-artemis-requirements-formalization.pdf) |

All 23 retained benchmark works are stored here as PDFs.

## Protocol-source material for dataset construction

These papers are not competing AI benchmarks. They are frozen primary sources
for dataset tasks:

| Work | Venue | Dataset role | Local copy |
|---|---|---|---|
| [Simple, Fast, and Practical Non-Blocking and Blocking Concurrent Queue Algorithms](https://doi.org/10.1145/248052.248106) | PODC 1996 | Queue sentinel, helping, and CAS linearization semantics. | [PDF](1996-michael-scott-queue.pdf) |
| [Hazard Pointers: Safe Memory Reclamation for Lock-Free Objects](https://doi.org/10.1109/TPDS.2004.8) | IEEE TPDS 2004 | Publish/validate, retirement, scan, reclamation, and ABA-safe reuse semantics. | [PDF](2004-hazard-pointers.pdf) |
| [Modular Verification of Safe Memory Reclamation in Concurrent Separation Logic](https://doi.org/10.1145/3622827) | OOPSLA 2023 | Mechanized integration oracle evidence for a Michael–Scott queue using two hazard shields and reusable allocation. | [PDF](2023-modular-safe-memory-reclamation.pdf) |
| [Termination Detection for Diffusing Computations](https://www.cs.utexas.edu/~EWD/ewd06xx/EWD687.PDF) | Information Processing Letters 1980 | Parent/debt conservation basis for the incarnation-fenced termination semantic variant. | [PDF](1979-dijkstra-scholten-ewd687.pdf) |
| [Reclaiming Memory for Lock-Free Data Structures: There Has to Be a Better Way](https://arxiv.org/abs/1712.01044) | arXiv 2017 | DEBRA/DEBRA+ epoch bags, announcements, and signal neutralization for the newly authored recovery-incarnation oracle. | [PDF](2017-brown-debra-plus.pdf) |
| [Design and Analysis of a Logless Dynamic Reconfiguration Protocol](https://doi.org/10.4230/LIPIcs.OPODIS.2021.26) | OPODIS 2021 | Per-node configuration terms and versions, quorum overlap, oplog/configuration composition, stale-install rejection, and leader completeness. | [PDF](2021-schultz-logless-dynamic-reconfiguration-opodis.pdf) |
| [Formal Verification of a Distributed Dynamic Reconfiguration Protocol](https://doi.org/10.1145/3497775.3503688) | CPP 2022 | Machine-checked inductive invariant, leader-completeness, and state-machine-safety evidence for the same protocol lineage. | [PDF](2022-schultz-formal-verification-dynamic-reconfiguration-cpp.pdf) |
| [There Is More Consensus in Egalitarian Parliaments](https://doi.org/10.1145/2517349.2517350) | SOSP 2013 | Leaderless dependency consensus with fast/slow quorum paths and explicit prepare recovery; primary source for the artifact-backed pilot. | [PDF](2013-moraru-egalitarian-paxos-sosp.pdf) |
| [TLA+ Case Study: A Resource Allocator](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator) | Technical note 2004 | Executable request, priority scheduling, partial grant/return, message-split refinement, and fairness semantics for the artifact-backed concurrent pilot. | [PDF](2004-merz-tla-resource-allocator-case-study.pdf) · [MIT notice](2004-merz-tla-resource-allocator-case-study.LICENSE.md) |
| [A Wait-Free Queue as Fast as Fetch-and-Add](https://doi.org/10.1145/2851141.2851168) | PPoPP 2016 | Fast FAA reservation, permanent unusable cells, bounded patience, published slow requests, peer helping, linearizability, and wait-freedom. | [PDF](2016-yang-mellor-crummey-wait-free-faa-queue.pdf) · [MIT artifact notice](2016-yang-mellor-crummey-wait-free-faa-queue.LICENSE) |
| [Seeing is Believing: A Client-Centric Specification of Database Isolation](https://doi.org/10.1145/3087801.3087802) | PODC 2017 | Snapshot capture, first-committer-wins write conflicts, stale-snapshot reads, disjoint writers, and intentional write skew. | [PDF](2017-crooks-client-centric-database-isolation-podc.pdf) · [rights record](2017-crooks-client-centric-database-isolation-podc.LICENSE.txt) · [MIT](2017-snapshot-conflict-key-value-transactions-artifact-MIT.LICENSE.txt) · [BSD-2-Clause](2017-snapshot-conflict-key-value-transactions-clientcentric-BSD-2-Clause.LICENSE.txt) |
| [Basil: Breaking up BFT with ACID (transactions)](https://doi.org/10.1145/3477132.3483552) | SOSP 2021 | Leaderless Byzantine transaction prepare, durable decisions, writeback, client recovery, and transaction-local fallback. | [PDF](2021-suri-payer-basil-sosp.pdf) · [MIT artifact notice](2021-suri-payer-basil-sosp.LICENSE) |
| [HotStuff: BFT Consensus with Linearity and Responsiveness](https://doi.org/10.1145/3293611.3331591) | PODC 2019 | Certified-tree proposals, quorum signatures, correct/Byzantine vote rules, grandparent locks, and two-link commit safety. | [PDF](2019-hotstuff-bft-consensus-podc.pdf) · [rights record](2019-hotstuff-bft-consensus-podc.LICENSE) |
| [Naiad: A Timely Dataflow System](https://doi.org/10.1145/2517349.2522738) and [The Naiad Clock Protocol](https://www.microsoft.com/en-us/research/wp-content/uploads/2013/02/paper.pdf) | SOSP 2013 / formal report | Reliable ordered delta broadcast, delayed progress estimates, exact in-transit accounting, and vacancy safety. | [SOSP PDF](2013-murray-naiad-timely-dataflow-sosp.pdf) · [formal report](2013-rodeheffer-naiad-clock-formal-report.pdf) · [MIT artifact notice](2013-naiad-clock-artifact-MIT.LICENSE.txt) |
| [Paxos Made Simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf) and the [official pinned TLA+ artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos) | Technical paper 2001 / executable artifact | Public anchor for quorum intersection, persistent promises, highest-prior safe-value selection, acceptance, learning, and agreement. | [PDF](2001-lamport-paxos-made-simple.pdf) · [MIT artifact notice](tlaplus-examples-47b0e2c.LICENSE) |

The corresponding artifact is pinned at
`kaist-cp/smr-verification@53fdc1648c17c5527c2499ed0ad10d55c01e1344`
and is BSD-3-Clause licensed.
