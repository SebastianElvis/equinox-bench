# Wasp asynchronous verifiable secret sharing

## What it is

This task models asynchronous verifiable secret sharing with a reliable-
broadcast subprotocol. It covers encrypted-deal validity, OK and READY quorum
steps, implications, share recovery, and final output.

## Why it is chosen

It is a multi-phase Byzantine protocol with interacting subprotocols and four
temporal properties. The model distinguishes a faulty dealer from faulty
participants and includes both normal output and implication/recovery paths.
The upstream small configuration keeps one faulty node while using a fair
dealer, so it runs quickly without deleting Byzantine behavior.

The package comes from an Apache-2.0 production repository. Its executable
model, helper modules, finite configuration, and properties are already
present upstream. No benchmark-authored protocol repair or finite bound is
needed.

## References

- [Immutable executable root](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS.tla)
- [Immutable reliable-broadcast dependency](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/RBC.tla)
- [Immutable TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS_N4F1_DealerFair.cfg)
- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)

## Artifact and prompt status

The importer copied the executable root, local reliable-broadcast and TLAPS
dependencies, exact TLC configuration, repository documentation, and license
byte-for-byte. `breadth-task.yaml` records each source path and hash.
`PROMPT.md` preserves the source state, quorum thresholds, Byzantine initial
messages, reliable-broadcast abstraction, fairness, and configured properties.
