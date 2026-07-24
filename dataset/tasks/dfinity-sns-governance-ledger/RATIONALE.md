# DFINITY SNS governance and ledger

## What it is

The SNS governance/ledger concurrency model, covering neuron operations and
asynchronous ledger-canister interactions.

## Why it is chosen

It is a distinct production protocol version with broad multi-process
transaction behavior and checked symmetry.

## References

- [Executable root](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/sns-governance-ledger/Governance_TLC.tla)
- [PlusCal-derived protocol module](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/sns-governance-ledger/Governance.tla)
- [TLC configuration](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/sns-governance-ledger/Governance_TLC.cfg)
- [Pinned repository](https://github.com/dfinity/formal-models/tree/09151cf5ea555afe62c5055b4188cfc54c7f98bf)
- [Apache-2.0 license](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/LICENSE)

## Status

The importer copied the root, dependency closure, configurations,
documentation, and license byte-for-byte. SANY succeeds. The operational
reconstruction is complete, so the package is `prompt_ready`; hidden semantic
tests are not yet attached.
