# Azure Cosmos DB anomalies

## What it is

An executable Azure Cosmos DB model that encodes witness traces for behaviors
under several consistency levels.

## Why it is chosen

It adds a real cloud-database consistency artifact with explicit read/write
histories and anomaly distinctions.

## References

- [Executable root](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/AnomaliesCosmosDB.tla)
- [Protocol documentation](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/README.md)
- [TLC configuration](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/AnomaliesCosmosDB.cfg)
- [Pinned repository](https://github.com/tlaplus/azure-cosmos-tla/tree/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary MIT license](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.

## Status

The importer copied both repositories byte-for-byte, and the primary upstream
configuration completed under the pinned TLC toolchain. The operational
reconstruction is complete, so the package is `prompt_ready`; hidden semantic
tests are not yet attached.
