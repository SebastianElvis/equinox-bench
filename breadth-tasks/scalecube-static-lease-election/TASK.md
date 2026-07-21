# Scalecube static lease election

## What this task is

This task models a two-phase, majority-based lease election protocol. It
combines promise ballots, lease expiration, same-owner renewal, takeover, and
fencing epochs.

## Why it was chosen

- It is a compact real-system election model with meaningful safety checks.
- The exact Apache-2.0 upstream source includes a bounded finite config.
- Its promise exception for a valid same-owner renewal creates a subtle guard.
- It is the static base of the linked dynamic reconfiguration task.

This task is source-ready but not semantically calibrated.

## Lineage

Its lineage is `static-expiring-lease-election`. It is linked to
`scalecube-self-electing-quorum` and must not be counted as a second
independent algorithm lineage.

## References

- [Pinned repository](https://github.com/scalecube/scalecube-prism/tree/8c78f56f1bae7b6876be7b8eb2d180306518ded9)
- [LeaseElection.tla](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/LeaseElection.tla)
- [LeaseElection.cfg](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/LeaseElection.cfg)
- [Model documentation](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/README.md)
- [Apache-2.0 license](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/LICENSE)
