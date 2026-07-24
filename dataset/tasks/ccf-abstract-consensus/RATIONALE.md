# CCF abstract consensus

## What it is

A bounded checker for CCF's abstract distributed-consensus model, including
append-only committed logs and suffix copying.

## Why it is chosen

It adds a compact industrial consensus abstraction whose configured checker
exercises relational, finite-set, and bounded-sequence helpers.

## References

- [Executable root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCabs.tla)
- [Protocol module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/abs.tla)
- [TLC configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCabs.cfg)
- [Pinned CCF repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [CCF Apache-2.0 license](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`,
`Relation`, and `SequencesExt`; their source paths and hashes are recorded in
the manifest.

## Status

The importer copied both repositories byte-for-byte. The primary upstream
configuration completed under the pinned TLC toolchain, so the package is
`smoke_validated`; its source-grounded prompt remains uncertified.
