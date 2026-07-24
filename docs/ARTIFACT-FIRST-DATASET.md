# Artifact-first dataset strategy

Date: 2026-07-20

## Decision

TLA-AgentBench will no longer scale by independently writing protocol
transition systems. Every scored golden spec must be grounded in an executable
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
does not execute or lacks enough operational detail, record the applicable
property as `not_satisfied`. Do not complete the model.

## Why this is sustainable

The unit of curation becomes an existing, reviewed specification root plus its
dependency closure, documentation, configurations, and properties. Curation
is then dominated by source checks, packaging, bounded execution, prompt
derivation, and hidden-test generation instead of protocol reimplementation.

This also improves construct validity. The hidden golden spec represents another
project's time-tested design artifact, not one benchmark curator's
interpretation of a paper.

## Verified source landscape

The curator source catalog is
[`src/tla_dataset_curator/sources/catalog.yaml`](../src/tla_dataset_curator/sources/catalog.yaml).
It records each major repository, its license policy, and its dataset role.
Run `uv run tlacurator list-sources` to validate and print the catalog.

Each task manifest pins the exact commit, paths, hashes, and license records
for the source that it imports. The catalog does not replace those task-level
source records.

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

The first pass is deliberately breadth-first. It records source-backed tasks
and their property states. The fast checks cover a reusable license, a pinned
executable root, sufficient documentation, one bounded execution, a
rationale, and lineage deduplication. Later work adds transform attestations,
trace suites, mutants, liveness counterfactuals, and expert review. Each
result updates one task property. No agent score changes these properties.

1. Discover repositories through the curated list and GitHub API.
2. Record a `not_satisfied` property for forks, mirrors, generated LLM specs,
   missing licenses, and isolated snippets without stable documentation.
3. Pin repository, commit, root module, dependency closure, configuration,
   license, and upstream prose.
4. Classify semantic roots; helper, model-check, and refinement modules do not
   automatically become independent tasks.
5. Reproduce upstream SANY/TLC/Apalache/TLAPS records before adaptation.
6. Generate a benchmark namespace and opaque observable aliases
   mechanically. The upstream transition relation remains byte-identical.
7. Derive the prompt from upstream prose under a recorded source-to-sentence
   mapping. Do not derive it from TLA comments or identifiers.
8. Derive positive traces from the upstream source and negative cases from
   upstream bugs, assertions, refinement failures, historical fixes, and
   mechanical mutants.
9. Run lexical/source-name leakage checks.
10. Record the result of each check in the applicable task property. Do not
    derive one general ready state.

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

Public golden specs are unavoidable under an artifact-first policy. Private tasks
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
GitHub long tail is fully audited. Unverified ledger slots remain explicit
gaps. Property filters can select a fixed allocation when an experiment needs
one. Agent scores do not replace tasks or change source admission. Models
written by curators remain prohibited. Cosmetic helper or configuration
duplication also remains prohibited.
