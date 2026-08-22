# Evolv-BFT Byzantine core

## Summary

This module models the Byzantine adversary boundary of Evolv-BFT's bounded
Chained HotStuff-style consensus core. Honest nodes propose, vote, form locks,
commit two- or three-chain decisions, time out, and change views; Byzantine
nodes may construct arbitrary bounded block links and vote freely.

## Why selected

It adds a distinct modern BFT lineage with explicit adversarial actions,
timeout-certificate recovery, lock synchronization, and both standard and
fast commit paths. Its original finite configuration checks three meaningful
honest-node safety properties with four nodes and one Byzantine participant.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The breadth importer copied the executable root, original mini configuration,
README, and license byte-for-byte from the exact audited commit. The manifest
records the source path and SHA-256 digest of every copied file. The root uses
only standard modules supplied by the TLA+ tools, so no external source
provider is needed.

The structured prompt is a prose reconstruction of the state, thresholds,
honest actions, Byzantine over-approximation, temporal behavior, and
properties documented by that immutable module. It does not copy TLA+
expressions; only the separately listed observable interface retains exact
operator names.

Package status: `prompt_ready`. The original configuration supplies a finite
checker instance for the three safety invariants; hidden behavior tests are
not yet attached.

**References.**

- [Immutable executable root](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla/EvolvbftByzantine.tla)
- [Immutable original TLC configuration](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla/EvolvbftByzantine_mini.cfg)
- [Immutable source documentation](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/README.md)
- [Pinned repository revision](https://github.com/LeaveSHY/Evolv-BFT-Artifact/tree/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0)
- [Apache-2.0 license at the pinned revision](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/LICENSE)
