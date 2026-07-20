# Kafka KRaft replication 3.5

## What it is

The Kafka 3.5 KRaft data-replication model, including controller, broker,
partition, and network behavior.

## Why it is chosen

It is a large, operationally documented storage-replication artifact with many
phases and interacting failure paths.

## References

- [Executable root](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.tla)
- [Protocol documentation](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/README.md)
- [TLC configuration](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.cfg)
- [Pinned repository](https://github.com/Vanlightly/kafka-tlaplus/tree/823615e8a0962d0160c11d9affb2576c56b7c054)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary MIT license](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.

## Status

The importer copied both repositories byte-for-byte and SANY succeeds. The
primary configuration exceeds the short smoke limit, but the source-grounded
operational reconstruction is complete, so the package is `prompt_ready`.
Hidden semantic tests are not yet attached.
