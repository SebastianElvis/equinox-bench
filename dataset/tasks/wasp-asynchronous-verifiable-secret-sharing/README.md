# Wasp asynchronous verifiable secret sharing

## Summary

This task models asynchronous verifiable secret sharing with a reliable-
broadcast subprotocol. It covers encrypted-deal validity, OK and READY quorum
steps, implications, share recovery, and final output.

## Why selected

It is a multi-phase Byzantine protocol with interacting subprotocols and four
temporal properties. The model distinguishes a faulty dealer from faulty
participants and includes both normal output and implication/recovery paths.
The source small configuration keeps one faulty node while using a fair
dealer, so it runs quickly without deleting Byzantine behavior.

The package comes from an Apache-2.0 production repository. Its executable
model, helper modules, finite configuration, and properties are already
present source. No benchmark-authored protocol repair or finite bound is
needed.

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

The source importer copied the executable root, local reliable-broadcast and TLAPS
dependencies, exact TLC configuration, repository documentation, and license
byte-for-byte. `hidden-eval-data/manifest.yaml` records each source path and hash.
`task-input/prompt.md` preserves the source state, quorum thresholds, Byzantine initial
messages, reliable-broadcast abstraction, fairness, and configured properties.

**References.**

- [Immutable executable root](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS.tla)
- [Immutable reliable-broadcast dependency](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/RBC.tla)
- [Immutable TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS_N4F1_DealerFair.cfg)
- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)
