# ArmoniK object processing level 1

## What it is

This task is the base level of ArmoniK's object-lifecycle model. It coordinates
registration, targeting, untargeting, and finalization of distributed task
objects.

## Why it is chosen

The model provides a small executable task with a nontrivial interaction
between lifecycle state and a separate target set. Its upstream configuration
checks type safety, target validity, permanent finalization, and two liveness
properties. It is level 1 of one object-processing lineage; levels 2 and 3 are
related semantic refinements, not independent algorithm lineages.

No transition, property, or finite bound was added for this benchmark package.
The selected commit predates later model-co-authored changes.

## References

- [Pinned repository](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- [Executable specification](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1.tla)
- [Exact finite configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1.cfg)
- [ArmoniK project](https://github.com/aneoconsulting/ArmoniK)
- [Apache-2.0 license](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/LICENSE)

## Imported files

The package contains byte-exact upstream files and records each hash in
`breadth-task.yaml`.
