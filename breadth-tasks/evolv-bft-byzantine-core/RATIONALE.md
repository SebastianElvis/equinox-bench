# Evolv-BFT Byzantine core

## What it is

This artifact models the Byzantine adversary boundary of Evolv-BFT's bounded
Chained HotStuff-style consensus core. Honest nodes propose, vote, form locks,
commit two- or three-chain decisions, time out, and change views; Byzantine
nodes may construct arbitrary bounded block links and vote freely.

## Why it is chosen

It adds a distinct modern BFT lineage with explicit adversarial actions,
timeout-certificate recovery, lock synchronization, and both standard and
fast commit paths. Its original finite configuration checks three meaningful
honest-node safety properties with four nodes and one Byzantine participant.

## References

- [Immutable executable root](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla/EvolvbftByzantine.tla)
- [Immutable original TLC configuration](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla/EvolvbftByzantine_mini.cfg)
- [Immutable upstream documentation](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/README.md)
- [Pinned repository revision](https://github.com/LeaveSHY/Evolv-BFT-Artifact/tree/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0)
- [Apache-2.0 license at the pinned revision](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/LICENSE)

## Artifact and prompt derivation

The breadth importer copied the executable root, original mini configuration,
README, and license byte-for-byte from the exact audited commit. The manifest
records the source path and SHA-256 digest of every copied file. The root uses
only standard modules supplied by the TLA+ tools, so no external source
provider is needed.

The structured prompt is a prose reconstruction of the state, thresholds,
honest actions, Byzantine over-approximation, temporal behavior, and
properties documented by that immutable module. It does not copy TLA+
expressions; only the separately listed observable interface retains exact
operator names.

Package status: `prompt_ready`. The original configuration supplies a finite
checker instance for the three safety invariants; hidden semantic tests are
not yet attached.
