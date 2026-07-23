# Alpha LL/SC with barrier ordering

## What it is

This task admits only load-locked, store-conditional, and memory-barrier
requests from the upstream Alpha request language. It composes reservation
pairing and interference semantics with cross-address barrier order.

## Why it is chosen

This is semantically distinct from LL/SC alone: `BeforeOrderOK` requires any
request before an intervening `MB` to precede every later request from that
processor, including LL/SC operations to different addresses. It is also
strictly narrower than the full Alpha task because ordinary reads and writes
are not admitted by the task environment.

## References

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `InnerAlpha.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`

## Artifact and prompt status

Every TLA+ file is byte-identical to the archive. The `{LL, SC, MB}` request
restriction is an environment scope stated in prose; no upstream transition
or definition was edited.

Status is `license_pending_private_calibration_only`. This is a project
handling restriction, not a grant of rights. The archive has no explicit
redistribution license, so the task is not release-eligible.

No finite TLC configuration is included. The action-valued request and
response interface constants require a TLA+ environment module, and authoring
that transition semantics is outside this byte-preserving intake.
