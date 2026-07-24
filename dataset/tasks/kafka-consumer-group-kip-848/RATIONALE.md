# Kafka consumer group KIP-848

## What it is

A model of Kafka's KIP-848 consumer-group membership and
assignment-convergence protocol.

## Why it is chosen

It adds realistic dynamic membership, epochs, coordinator messages, and
convergence from an upstream industrial model.

## References

- [Executable root](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/groupprotocol/consumer_group_protocol_kip_848_v2.tla)
- [TLC configuration](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/groupprotocol/consumer_group_protocol_kip_848_v2.cfg)
- [Pinned repository](https://github.com/Vanlightly/kafka-tlaplus/tree/823615e8a0962d0160c11d9affb2576c56b7c054)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary MIT license](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.

## Status

The importer copied both repositories byte-for-byte and SANY succeeds. The
primary configuration reaches an upstream checked-property violation, so the
package remains `imported` pending semantic audit.
