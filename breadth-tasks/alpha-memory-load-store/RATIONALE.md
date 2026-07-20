# Alpha load/store weak-memory scope

## What it is

This task isolates reads and masked writes from the upstream Alpha axiomatic
memory model. It exercises per-location order, reads-from selection, masked
updates, and different-address reordering without barriers or LL/SC.

## Why it is chosen

It is the smallest operationally meaningful scope in the archive and provides
an anchor for distinguishing ordinary weak-memory reasoning from the added
barrier and reservation semantics of the other Alpha tasks.

## References

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root in the archive: `InnerAlpha.tla`
- Dependencies in the archive: `AlphaInterface.tla`, `AlphaConstants.tla`

## Artifact and prompt status

All imported TLA+ files are byte-identical to the archive. The operation
restriction is stated only in the natural-language environment contract; no
transition system was authored or rewritten.

The archive has no explicit redistribution license. Status:
`license_pending_private_calibration_only`. The label is a project handling
restriction, not a grant of rights; release eligibility remains blocked.

No finite TLC configuration is included. The upstream interface deliberately
leaves the action-valued environment constants unspecified; binding them
requires a TLA+ environment module, which would add transition semantics and
is outside this byte-preserving import.
