# Alpha memory-barrier scope

## What it is

This task adds Alpha `MB` requests to reads and masked writes. It makes the
cross-address request-order rule observable while retaining the same
reads-from and write-serialization axioms.

## Why it is chosen

It is a genuine semantic extension of the load/store task: executions that
reorder requests across an intervening barrier are excluded. This directly
tests whether an agent can formalize ordering constraints without collapsing
the whole model to sequential consistency.

## References

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `InnerAlpha.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`

## Artifact and prompt status

The TLA+ files are exact archive bytes. The admitted request kinds are an
environment scope in prose, not an edit to upstream semantics.

Status is `license_pending_private_calibration_only`; the archive contains no
explicit redistribution license, so this task cannot be released.

No TLC configuration is supplied because the action-valued interface
constants require a TLA+ environment module. Authoring one would add
transition semantics, contrary to this import's byte-preservation rule.
