# Wildfire NUMA cache coherence

## What it is

This task reconstructs the full published Wildfire Challenge model: a
directory-based NUMA cache-coherence protocol with non-FIFO control queues,
separate fill traffic, local/global switch forwarding, shadowing, eviction,
memory barriers, and LL/SC.

## Why it is chosen

It is a large, time-tested human-authored industrial protocol artifact whose
multi-layer communication and subtle queue-ordering rules are substantially
harder than litmus-scale weak-memory tasks. The deliberately inserted safety
bug also prevents a superficial assumption that the reference artifact is a
proof of correctness.

## References

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `Wildfire.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`

## Artifact and prompt status

All TLA+ modules are exact archive bytes. The task explicitly targets the
published buggy challenge model rather than claiming it is a corrected
implementation.

Status is `license_pending_private_calibration_only`; the archive includes no
redistribution license, so the task is private-calibration-only.

No finite TLC configuration is supplied. The source leaves request and
response interface actions unspecified, and an executable harness would need
new TLA+ environment transitions. The source also provides neither a
refinement mapping nor a corrected Wildfire module. Consequently, a separate
“refinement/bug challenge” package would duplicate this transition system or
require curator-authored semantics and was intentionally not created.
