# Source and rights audit

## Primary paper

Howard, Malkhi, and Spiegelman, *Flexible Paxos: Quorum Intersection
Revisited*, OPODIS 2016, DOI
[10.4230/LIPIcs.OPODIS.2016.25](https://doi.org/10.4230/LIPIcs.OPODIS.2016.25).
The paper and Dagstuhl metadata specify CC BY 3.0. The locally archived PDF
has SHA-256
`546c308aaf585e30a22e7998207e52659a0c01a5f1cd16f47d113d7a1c43eacc`.

The audit checked Sections 2, 3, and 5 and the artifact cited by the paper.
The central retained claim is exactly that each phase-one quorum intersects
each phase-two quorum, while quorums within either phase may be disjoint.

## Primary artifact

The paper's cited repository is pinned at commit
[`89cab546f62172c8f346673983b09f7315561024`](https://github.com/fpaxos/fpaxos-tlaplus/tree/89cab546f62172c8f346673983b09f7315561024).
`FPaxos.tla` has SHA-256
`3bba1569379052cf9c7259d15b44962807d19eaeb264aa0e6af6eb528a898568`.
Its explicit MIT license has SHA-256
`ab7584fabec7e840a6669e2bcf029776eb87df4e1d531be835e95d9cb0385c97`.
Both are archived under `docs/related-work/`.

The official TLA+ Examples repository at pinned revision
[`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/fpaxos/README.md)
indexes the same author artifact. The index snapshot has SHA-256
`b7e9b28397fd5805a22d3f92688b9d7ac252f2e0c50d65e1cdbd30dde374f755`.

## Oracle derivation

The new oracle was written from the audited protocol facts and does not copy
artifact expressions. It adds explicit client submission, a finite ballot
bound, a learner action, weak fairness, and benchmark-facing record schemas.
These additions make the behavior executable and testable without changing
the phase-one recovery or phase-two decision rule.

No source code outside the MIT artifact is incorporated. Paper redistribution
is permitted under CC BY 3.0 with the attribution recorded above.
