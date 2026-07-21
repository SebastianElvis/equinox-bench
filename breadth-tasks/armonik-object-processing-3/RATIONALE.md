# ArmoniK object processing level 3

## What it is

This task extends the ArmoniK object lifecycle with data purge and metadata
deletion. It refines level 2 by projecting a purged object back to completed.

## Why it is chosen

This is the richest of the three object-lifecycle levels. The agent must
coordinate lifecycle state, target membership, monotonic deletion, data-free
deletion guards, and a temporal refinement. The exact upstream configuration
checks four safety invariants, two permanence properties, and refinement of
level 2. It remains part of the same object-processing lineage, not a separate
lineage.

No transition, property, refinement mapping, or finite bound was added. The
selected commit predates later model-co-authored changes.

## References

- [Pinned repository](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- [Executable specification](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing3.tla)
- [Exact finite configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing3.cfg)
- [Level-2 theorem interface used by the refinement](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2Theorems.tla)
- [Apache-2.0 license](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/LICENSE)

## Imported files

The package contains the exact transitive source closure and records every
byte hash in `breadth-task.yaml`.
