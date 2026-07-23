# LinkedIn Venice LeapFrog divergence detection

## What this task is

This task asks an agent to reconstruct a WAL-based checker that compares two
active datastore replicas using vector high-water marks. It must detect
permanent divergence without flagging temporary eventual-consistency history.

## Why it was chosen

- It is a production-oriented storage diagnostics protocol, not a standard
  textbook consensus example.
- It combines replicated writes, asymmetric faults, vector metadata,
  incremental log scanning, and control records.
- Its exact upstream config checks both safety and liveness.
- Its exact run explores 52,917 distinct states, so it is practical but much
  richer than a small anchor.

The task is source-ready but not semantically calibrated.

## References

- [Pinned repository](https://github.com/linkedin/venice/tree/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5)
- [LeapFrog model](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeapFrog/leapfrog.tla)
- [Model-checking wrapper](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeapFrog/MCleapfrog.tla)
- [Finite configuration](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeapFrog/MCleapfrog.cfg)
- [BSD-2-Clause license](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/LICENSE)
