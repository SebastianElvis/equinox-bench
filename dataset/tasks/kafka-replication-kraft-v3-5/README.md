# Kafka KRaft replication 3.5

## Summary

The Kafka 3.5 KRaft data-replication model, including controller, broker,
partition, and network behavior.

## Why selected

It is a large, operationally documented storage-replication module with many
phases and interacting failure paths.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied both repositories byte-for-byte. SANY succeeds. The
primary configuration exceeds the short smoke limit. The operational reconstruction
is based on the source documentation and is complete. Thus, the package is
`prompt_ready`.
Hidden behavior tests are not yet attached.

**References.**

- [Executable root](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.tla)
- [Protocol documentation](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/README.md)
- [TLC configuration](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.cfg)
- [Pinned repository](https://github.com/Vanlightly/kafka-tlaplus/tree/823615e8a0962d0160c11d9affb2576c56b7c054)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary MIT license](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.
