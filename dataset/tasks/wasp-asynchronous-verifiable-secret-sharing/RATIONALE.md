# Wasp asynchronous verifiable secret sharing

## Summary

This task models asynchronous verifiable secret sharing with a reliable-
broadcast subprotocol. It covers encrypted-deal validity, OK and READY quorum
steps, implications, share recovery, and final output.

## Why selected

It is a multi-phase Byzantine protocol with interacting subprotocols and four
temporal properties. The model distinguishes a faulty dealer from faulty
participants and includes both normal output and implication/recovery paths.
The upstream small configuration keeps one faulty node while using a fair
dealer, so it runs quickly without deleting Byzantine behavior.

The package comes from an Apache-2.0 production repository. Its executable
model, helper modules, finite configuration, and properties are already
present upstream. No benchmark-authored protocol repair or finite bound is
needed.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the executable root, local reliable-broadcast and TLAPS
dependencies, exact TLC configuration, repository documentation, and license
byte-for-byte. `task.yaml` records each source path and hash.
`PROMPT.md` preserves the source state, quorum thresholds, Byzantine initial
messages, reliable-broadcast abstraction, fairness, and configured properties.

**References.**

- [Immutable executable root](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS.tla)
- [Immutable reliable-broadcast dependency](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/RBC.tla)
- [Immutable TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS_N4F1_DealerFair.cfg)
- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)
