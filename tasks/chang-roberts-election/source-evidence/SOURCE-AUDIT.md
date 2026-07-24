# Chang–Roberts election: source and rights audit

## Primary sources

- Ernest J. H. Chang and Rosemary Roberts, “An Improved Algorithm for
  Decentralized Extrema-Finding in Circular Configurations of Processes,”
  *Communications of the ACM* 22(5), 1979, pp. 281–283.
  DOI: <https://doi.org/10.1145/359104.359108>.
- Official TLA+ Examples artifact, `specifications/chang_roberts`, pinned at
  revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`:
  <https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts>.
- Pinned specification:
  <https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/ChangRoberts.tla>.

The archived paper is
`docs/related-work/1979-chang-roberts-decentralized-extrema-finding.pdf`
(SHA-256 `3f0edb776bb51ddf7375c2a1e448b515b8fd7d6ba25a35fff623b31432f89379`).
It was retrieved from an IIT Kharagpur course mirror:
<https://cse.iitkgp.ac.in/~agupta/distsys/LeaderElection-ChangRoberts.pdf>.
The DOI is the authoritative bibliographic pointer.

## Semantic audit

The 1979 paper describes a unidirectional ring in which participating processes
forward an extremum candidate and the **greatest** identifier survives. The
official TLA+ artifact implements the order-dual convention: an initiating
process loses and forwards when the received identifier is smaller, so the
**least initiating** identifier wins. The benchmark deliberately follows the
pinned executable artifact and states this convention explicitly. It does not
claim that the minimum-order model is a verbatim transcription of the paper.

Other audited artifact semantics are preserved:

- any subset of nodes may initiate;
- channels are unordered sets indexed by receiver;
- startup is a one-time local step;
- a non-candidate forwards every received identifier;
- a candidate forwards a smaller identifier and becomes lost, discards a
  greater identifier, and wins on receiving its own identifier;
- weak fairness is imposed on each node's combined startup/receive step;
- progress is conditional on at least one initial candidate.

The benchmark replaces the artifact's sequence-valued `Id` constant with four
scalar identifier constants and reconstructs the required `Id` operator. This
is a finite-configuration encoding choice necessitated by TLC configuration
syntax, not a protocol change.

## Rights

The TLA+ Examples repository is MIT licensed. The pinned artifact, README, and
repository license are archived locally; their hashes are recorded in the fact
sheet. The benchmark's prose and oracle are newly authored and do not reproduce
paper prose.

The paper PDF carries ACM copyright and a limited copying notice. It is retained
as a research-source copy for this private curation repository; no claim of
redistribution permission is made. A public release must either omit this PDF
or obtain permission, while retaining the DOI and bibliographic citation.

## Disposition

Selected for the public development split. The source is operationally
complete, the state space is small enough for exhaustive TLC, and the
paper/artifact order-duality creates a useful, explicitly documented semantic
discriminator.
