# Improved SDP zero-trust access protocol

## Summary

This package imports an executable TLA+ model of an improved software-defined
perimeter. It combines SPA authentication, firewall rule installation, TCP
connection setup, NAT, and an active attacker.

## Why selected

It is a useful hard distributed-protocol task because several roles and two
communication planes interact. Its source configuration checks both safety
and temporal properties. The model also distinguishes replay, spoofing,
eavesdropping, firewall drops, and legitimate access.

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
| `bounded_behavior_comparison` | `unknown` | the bounded behavior comparison record is stale. |
| `task_definition` | `not_satisfied` | the current task definition review found that the prompt is not self-contained. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: the bounded behavior comparison record is stale.
- `task_definition` is `not_satisfied`: the current task definition review found that the prompt is not self-contained.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the root, protocol module, TLC configuration, source
README, CommunityModules dependencies, and licenses byte-for-byte. The manifest
pins both source commits and records SHA-256 digests.

**References.**

- [Immutable executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/MC.tla)
- [Immutable protocol model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/SPA_Attack_New.tla)
- [Immutable TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/MC.cfg)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/README.md)
- [Published paper](https://doi.org/10.1145/3558819.3558826)
- [Pinned MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
