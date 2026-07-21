# ArmoniK task processing level 1

## What it is

This task models the abstract task lifecycle of the ArmoniK distributed
scheduler. Tasks move through registration, staging, assignment, processing,
and finalization. The model also permits release and discard paths.

## Why it is chosen

The task is a compact distributed-coordination anchor with both safety and
liveness checks. Its exact upstream configuration is finite and fast, while
the state machine still requires set-valued atomic actions, release behavior,
strong and weak fairness, and several temporal properties. It comes from the
formal model of a production distributed DAG scheduler.

No transition, property, or finite bound was added for this benchmark package.
The selected commit predates later changes that name evaluated language models
as co-authors.

## References

- [Pinned repository](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- [Executable specification](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.tla)
- [Exact finite configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.cfg)
- [ArmoniK project](https://github.com/aneoconsulting/ArmoniK)
- [Apache-2.0 license](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/LICENSE)

## Imported files

The package copies the root, its exact configuration, the full TLA+ dependency
closure, tool-version metadata, repository documentation, and licenses
byte-for-byte. Their hashes are recorded in `breadth-task.yaml`.
