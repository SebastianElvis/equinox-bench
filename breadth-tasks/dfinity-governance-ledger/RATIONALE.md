# DFINITY governance and ledger

## What it is

A PlusCal-derived model of concurrent calls between the Internet Computer
governance and ledger canisters.

## Why it is chosen

It provides a mature, large transaction workflow with many interleaving
process types and an upstream TLC configuration.

## References

- [Executable root](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance_TLC.tla)
- [PlusCal-derived protocol module](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance.tla)
- [TLC configuration](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance.cfg)
- [Pinned repository](https://github.com/dfinity/formal-models/tree/09151cf5ea555afe62c5055b4188cfc54c7f98bf)
- [Apache-2.0 license](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/LICENSE)

## Status

The importer copied the root, dependency closure, configuration,
documentation, and license byte-for-byte. SANY succeeds, but the primary
configuration exceeded the 60-second smoke limit; the package therefore
remains `imported`.
