# CCF multi-node consistency

## What it is

CCF's bounded multi-node consistency model, extending its single-node history
with view changes, rollback, and ledger truncation.

## Why it is chosen

It adds a difficult interaction among transaction visibility, invalidation,
rollback, and leader/view evolution from an industrial artifact.

## References

- [Executable root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCMultiNode.tla)
- [Protocol module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MultiNode.tla)
- [TLC configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCMultiNode.cfg)
- [Pinned CCF repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [CCF Apache-2.0 license](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.

## Status

The importer copied both repositories byte-for-byte, and the primary upstream
configuration completed under the pinned TLC toolchain. The operational
reconstruction is complete, so the package is `prompt_ready`; hidden semantic
tests are not yet attached.
