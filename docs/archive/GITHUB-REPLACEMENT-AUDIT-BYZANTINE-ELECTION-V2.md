# GitHub replacement audit v2: distributed protocols

## Result

This search did not find a clean new Byzantine agreement or broadcast lineage.
It found one strong new distributed recovery task that passes every strict
source gate:

- **Wasp consensus-journal recovery** is admitted.

This follows the updated policy that the 90/60 domain split is a target, not a
hard blocker. The exact evidence is in
[`registry/github-replacement-audit-byzantine-election-v2.yaml`](../registry/github-replacement-audit-byzantine-election-v2.yaml).

## Admitted source

### Wasp consensus-journal recovery

The model describes how replicas recover a lagging consensus-log index. A
replica catches up after receiving `F+1` matching reports for a higher index. A
set of `N-F` correct replicas at the same index can advance the journal. The set
of correct replicas may change, but at least `N-F` must remain correct.

It was chosen because it is an old implementation-repository artifact with:

- Apache-2.0 licensing.
- Auditable human authorship from 2022.
- An exact finite config for four nodes and one fault.
- A real temporal property, `SomeNodesReachMaxLogIndex`.
- Dynamic failure membership, quorum recovery, and termination behavior.
- A complete unchanged TLC run in 18 seconds.

The run generated 671,873 states, found 66,240 distinct states, and reached
depth 18. See the immutable [source](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal.tla),
[config](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal_N4F1.cfg),
[license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE),
and [authorship commit](https://github.com/iotaledger/wasp-legacy/commit/01f7c058de6d0321e499dec2ad9c5503b2194cf7).

This is a recovery and termination task. It uses Byzantine quorum sizes, but
faulty nodes do not send equivocal messages. It must not be labeled Byzantine
agreement or broadcast.

## Important rejections

| Candidate | Decision | Reason |
|---|---|---|
| [Reusable DAG consensus verification](https://github.com/pranavg5526/Reusable-Formal-Verification-of-DAG-based-Consensus/tree/9e4c9629eb283c7c34b6ffcf7956bc72a3e26e5d) | Reject | Clean academic history and BSD license, but no cfg exists, TLAPS is missing, and no bounded property is configured. |
| [Evolv-BFT](https://github.com/LeaveSHY/Evolv-BFT-Artifact/tree/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0) | Reject | A path-changing commit says the history was rewritten and author identity removed. Authorship is not auditable. |
| [Ben-Or common coin](https://github.com/marjasi/tla_guidelines/tree/14b0c7fa865aef78233b76262e14379f12791712) | Reject | The exact config requests an operator that is commented out in the exact root. TLC rejects the unchanged pair. |
| [TezEdge Tenderbake](https://github.com/tezedge/tezedge-specification/tree/bd4538407bd54b137a436e71cbb491b3b7f2e03e/consensus/Tenderbake) | Reject | Excellent 2021 human-authored BFT artifact, but the unchanged run exceeds 120 seconds. |
| [Cjen1 PNoC](https://github.com/Cjen1/consensus-tlaplus/tree/48d85802c39cb46c92d033d093d4095ea746fdd9) | Reject | Quorum voting has no Byzantine process behavior and lacks enough protocol prose. |
| Specula AptosBFT, Quantum Coin, and verified PBFT | Reject | No clear repository license covers the TLA+ files. |
| [tla-rs PBFT](https://github.com/stonysystems/tla-rs/tree/64dcb3ce5ccbc9f9f12e3b14883efcb2f4c2fffb) | Reject | The exact PBFT history names Claude Opus 4.6 as co-author. |

## Recommendation

Compare Wasp consensus-journal recovery with the other ready candidates before
importing it. Continue looking for an independently authored Byzantine lineage,
but do not weaken the license, authorship, exact-config, or runtime gates.
