# Source audit

The pinned TLA+ Examples revision contains an index, not an embedded
specification:

- [official pinned index](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos/README.md);
- [pinned external abstract module](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/MultiPaxos.tla),
  SHA-256 `a74b203e869633174aee663514d5c1cce05046a825d62eb5886e2e4ccecf1951`;
- [pinned external distributed module](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/DistributedMultiPaxos.tla),
  SHA-256 `4a6422f1932ca32553f222ca5aa8ce2da1ac4074a1234625f40f77c5ee23571c`;
- [pinned MIT license](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/LICENSE.md),
  archived as
  `docs/related-work/2023-losa-multipaxos-artifact-MIT.LICENSE.txt`,
  SHA-256 `d70bfebb2814b649687267e6b40e83dc9487102b66f5d6c34a1972aafd342a19`.

Primary explanatory references are:

- van Renesse and Altınbüken,
  [*Paxos Made Moderately Complex*](https://doi.org/10.1145/2673577),
  DOI `10.1145/2673577`, archived as
  `docs/related-work/2015-van-renesse-altinbuken-paxos-moderately-complex.pdf`,
  SHA-256 `d71574471b98a642c96ac4601e2d6092e2795f9c4b15b3706d4893d8277eb140`;
- Lamport,
  [*Generalized Consensus and Paxos*](https://www.microsoft.com/en-us/research/publication/generalized-consensus-and-paxos/),
  MSR-TR-2005-33 with no DOI, archived as
  `docs/related-work/2005-lamport-generalized-consensus-paxos-msr-tr.pdf`,
  SHA-256 `da281ed54ef5d8967cfddec6a444911940fcd586d2363ed0c58b7bfaf1bc6492`.

The abstract artifact omits the network and explicit leaders; the distributed
artifact includes phase 1a/1b and 2a messages but explicitly omits learners
and 2b messages. The benchmark preserves their ballot history,
conservative-ballot, per-instance highest-prior-vote, and message-set
semantics. It adds explicit immutable ballot ownership, phase 2b, learning,
and contiguous in-order application from the replicated-state-machine
presentation in the primary paper.

The source has no temporal fairness formula. Therefore safety remains valid
under stopping and message loss, while benchmark liveness is stated only for
the weakly fair nonfaulty leader/quorum/learner/application path. It does not
claim progress amid indefinite competing lower ballots.
