# Scalecube dynamic self-electing quorum

## What this task is

This task models lease election while the acceptor configuration changes one
member at a time. A leader-driven handoff carries a fencing epoch into a
majority of the new configuration.

## Why it was chosen

- It combines lease expiration, quorum overlap, fencing, and reconfiguration.
- The exact Apache-2.0 upstream source includes a finite safe configuration.
- The upstream project also includes two unchanged negative configurations
  that explain why the safe guards matter.
- The linked static lease task exposes the base protocol without dynamic
  membership.

This task is source-ready but not semantically calibrated.

## Lineage

Its lineage is `leader-driven-self-electing-lease-quorum`. It is related to,
but semantically different from, `scalecube-static-lease-election`.

## References

- [Pinned repository](https://github.com/scalecube/scalecube-prism/tree/8c78f56f1bae7b6876be7b8eb2d180306518ded9)
- [SelfElectingQuorum.tla](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/SelfElectingQuorum.tla)
- [SelfElectingQuorum.cfg](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/SelfElectingQuorum.cfg)
- [Model documentation](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/README.md)
- [Apache-2.0 license](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/LICENSE)
