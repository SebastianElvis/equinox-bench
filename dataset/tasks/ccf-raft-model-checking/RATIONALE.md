# CCF Raft Model Checking

## What it is

This package imports Microsoft CCF's exhaustive model-checking wrapper for its production Raft specification. The model covers pre-voting, signatures, rollback, node retirement, and configuration changes in addition to ordinary Raft replication.

## Why it is chosen

It contributes a production-maintained consensus artifact whose state and transition structure is much richer than textbook Raft. Its implementation-specific membership states and signing rules are useful contamination-resistant details for a hard NL-to-TLA+ task.

## References

- [Immutable upstream model-checking root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.tla)
- [Immutable upstream protocol module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/ccfraft.tla)
- [Immutable upstream configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.cfg)
- [CCF consensus-verification paper and NSDI 2025 presentation](https://www.usenix.org/conference/nsdi25/presentation/howard)
- [Pinned upstream repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162)

## License and artifact status

The protocol module explicitly states CC BY 4.0 and attributes the Raft-derived work; the package preserves that header and the repository's Apache-2.0 license file. Community and TLA+ standard-module dependencies are separately pinned with their licenses. SANY succeeds under TLA+ Tools 1.7.4. The benchmark supplies a bounded semantic sidecar rather than relying on the upstream configuration's newer `POSTCONDITION` directive. The package is executable and has a bounded semantic contract, but the reconstruction prompt is not yet claimed to be semantically complete: its large action surface still requires a separate guard-and-effect audit and bidirectional gold validation.
