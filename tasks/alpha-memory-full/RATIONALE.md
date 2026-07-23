# Full Alpha weak-memory model

## What it is

This is the complete operational scope of the archive's Alpha memory model:
ordinary loads and stores, barriers, and LL/SC, all governed by the same
partial-order and value axioms.

## Why it is chosen

It composes every mechanism isolated by the three narrower tasks. The
interaction among barriers, source order, masked writes, response order, and
LL/SC interference makes it the hardest Alpha reconstruction task.

## References

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `InnerAlpha.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`

## Artifact and prompt status

All TLA+ files are exact archive bytes, and no replacement transition system
or semantic wrapper has been introduced.

Status is `license_pending_private_calibration_only`; the archive provides no
explicit redistribution license, so release remains blocked.

No finite TLC configuration is present because a runnable environment must
define the action-valued request and response interface constants. Doing so
would require new TLA+ transition semantics and is intentionally deferred.
