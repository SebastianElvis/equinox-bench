# Improved SDP zero-trust access protocol

## What it is

This package imports an executable TLA+ model of an improved software-defined
perimeter. It combines SPA authentication, firewall rule installation, TCP
connection setup, NAT, and an active attacker.

## Why it is chosen

It is a useful hard distributed-protocol task because several roles and two
communication planes interact. Its upstream configuration checks both safety
and temporal properties. The model also distinguishes replay, spoofing,
eavesdropping, firewall drops, and legitimate access.

## References

- [Immutable executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/MC.tla)
- [Immutable protocol model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/SPA_Attack_New.tla)
- [Immutable TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/MC.cfg)
- [Immutable artifact documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/README.md)
- [Published paper](https://doi.org/10.1145/3558819.3558826)
- [Pinned MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)

## Artifact status

The importer copied the root, protocol module, TLC configuration, artifact
README, CommunityModules dependencies, and licenses byte-for-byte. The manifest
pins both source commits and records SHA-256 digests.
