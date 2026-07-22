# Byzantine and weak-memory source audit

## Result

The search found six executable Byzantine candidates for private pilot use.
Three are clean source-admission matches. Three need a final lineage, category,
or license decision before public release.

The search found no ready weak-memory source. The six weak-memory replacement
slots stay open.

The full evidence is in
[`registry/github-audit-byzantine-weak-memory-v1.yaml`](../registry/github-audit-byzantine-weak-memory-v1.yaml).

## Ready Byzantine sources

| Source | What it models | Fresh TLC result | Decision |
|---|---|---:|---|
| [Wasp Bracha RBC](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha) | Reliable broadcast with a Byzantine sender, ECHO/READY thresholds, agreement, validity, and totality | 2,444 distinct states, 5 s | Ready |
| [Wasp ACSS](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss) | Asynchronous secret sharing with RBC, faulty nodes, deal checks, implication, and recovery | 298 distinct states, 1 s | Ready with the fair-dealer config |
| [Evolv-BFT](https://github.com/LeaveSHY/Evolv-BFT-Artifact/tree/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla) | Multi-view BFT safety, locks, and commit-prefix consistency | 224,502 distinct states, 7 s | Ready |
| [Gemot HotStuff](https://github.com/justinstimatze/gemot/tree/bfd99b5f8b98e0292aaa00427d49b8b1801c2268/specs) | Chained HotStuff with Byzantine replicas, view change, quorum certificates, and commit safety | 7,227 distinct states, 3 s | Ready as a HotStuff variant |
| [Viri HotStuff-2](https://github.com/RockyOmvi/Viri/tree/b270c7b57aa3cf7a316a6ac1d11ba82e79c53fb8/docs/tla) | Byzantine sends, equivocation, quorum safety, and one bounded height | 920 distinct states, 2 s | Private non-commercial use; BUSL review needed |
| [Navio checkpoint accountability](https://github.com/nav-io/navio-bridge-protocol/tree/797b8fae549bbab201a9c8a0247f772e213a3003/spec/bridge/tla) | Weighted Byzantine checkpoint conflict and slashable-accountability guarantees | 34,040 distinct states, 3 s | Ready if checkpoint agreement is in category scope |

The two HotStuff sources are useful semantic variants, but they should not be
reported as two independent algorithm families. The Navio task is also near a
category boundary. These facts matter for the 120-lineage and 30-variant rule.

## Important rejections

- [Heidi Howard's PBFT model](https://github.com/heidihoward/pbft-tlaplus/tree/b051d12f9ae0e6b6247f21c0cb34f305211e27e4)
  reaches a configured invariant violation.
- [Iroha Sumeragi](https://github.com/hyperledger-iroha/iroha/tree/fbe677b98ed309808074ec5a0a8a16de2a0c2286/docs/formal/sumeragi)
  reaches a configured property violation.
- [Alpenglow verifier](https://github.com/iamaanahmad/alpenglow-verifier/tree/57fb6c62ca38ff1ffc3556293610466c76cfe37e)
  and [Ben-Or guideline models](https://github.com/marjasi/tla_guidelines/tree/14b0c7fa865aef78233b76262e14379f12791712/Specifications)
  exceed the 120-second source-screen limit.
- [TetraBFT](https://github.com/nano-o/tetrabft-tla/tree/d0d198c8e581612607d28e7b9321ec10d809076e),
  [Sailfish](https://github.com/nano-o/dag-consensus/tree/d5e9a8920523c01b7b8de64b48ee1bf529b5db1),
  and [Pirateship](https://github.com/PirateshipOrg/pirateship-tla/tree/2b11049ac5286db97e4f65d3c722ccd39eeba54e)
  have no explicit redistribution license.

## Weak-memory result

GitHub code search used `storeBuffer`, `weak memory`, `memory_order`, `TSO`,
`mfence`, and `release acquire` over TLA+ files.

The new [Agner Chase-Lev model](https://github.com/Chemiseblanc/agner/tree/8773e5b3bf81848578fc63b50c7c18715f19a1e7/spec/implementation/runtime/work_stealing/chase_lev_deque)
looks promising at first. It is not usable because the repository has no
license and its own README says it is a publication abstraction, not a full
weak-memory model. It has no reads-from, store-buffer, per-thread visibility,
or reordering state.

Other hits repeat known problems:

- memory-order names with sequentially consistent behavior;
- generated Specula or model-synthesis output;
- a real weak-memory paper without released source;
- a real TLA+ weak-memory model without a license or upstream config.

The correct next step is author contact or a licensed archival release. We
should not weaken the source rules or relabel SC models as weak memory.

## Recommended next action

Import and validate Wasp Bracha RBC, Wasp ACSS, and Evolv-BFT first. They are
the cleanest new Byzantine sources. Use Gemot as a semantic variant if the
variant budget allows it. Decide the Navio category and Viri license policy
before importing those two.

Keep all six weak-memory slots open. Contact the authors of the
[Alpha/Wildfire challenge](https://lamport.org/tla/wildfire-challenge.html),
the [Cai TSO/WMM work](https://openresearch-repository.anu.edu.au/items/f7296aab-2773-40ad-9fe3-fe6b4d26da25),
and the [MCA ARMv8 TLA+ paper](https://doi.org/10.1142/S0218126625300089) for
licensed source bundles and original finite configs.
