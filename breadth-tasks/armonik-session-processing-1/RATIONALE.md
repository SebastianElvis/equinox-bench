# ArmoniK session processing level 1

## What it is

This task models the lifecycle of sessions in the ArmoniK distributed
scheduler. A session is a logical container for task graphs and their objects.
It may be opened, paused, resumed, aborted, closed, purged, and deleted.

## Why it is chosen

The task adds a distinct scheduler-coordination state machine rather than
another task or object refinement. It tests a seven-state lifecycle, grouped
atomic operations, weak fairness for resume, and temporal permanence and
resolution properties. Its exact upstream configuration is small and fully
executable.

No transition, property, or finite bound was added for this benchmark package.
The selected commit predates later model-co-authored changes.

## References

- [Pinned repository](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- [Executable specification](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/SessionProcessing1.tla)
- [Exact finite configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/SessionProcessing1.cfg)
- [ArmoniK project](https://github.com/aneoconsulting/ArmoniK)
- [Apache-2.0 license](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/LICENSE)

## Imported files

The package copies the exact root, finite configuration, dependency closure,
metadata, and licenses. Each hash appears in `breadth-task.yaml`.
