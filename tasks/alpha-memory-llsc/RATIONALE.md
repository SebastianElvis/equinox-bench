# Alpha LL/SC weak-memory scope

## What it is

This task isolates load-locked and store-conditional requests, including
successful pairing, interference, failure, reads-from, and masked updates.

## Why it is chosen

LL/SC introduces reservation-style semantics absent from ordinary
load/store tasks. It tests relational reasoning across two operations and
interference from other processors while preserving weak execution order.

## References

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `InnerAlpha.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`

## Artifact and prompt status

All TLA+ inputs are copied byte-for-byte. The environment restriction to
`LL` and `SC` is stated in prose and does not alter the transition system.

Status is `license_pending_private_calibration_only`; no redistribution
license appears in the archive, so this task is not release-eligible.

No finite TLC configuration is included because specifying the environment's
action-valued interface constants requires an additional TLA+ transition
module, which this provenance-preserving intake forbids.
