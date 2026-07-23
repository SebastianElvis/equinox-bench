# Selection rationale: Byzantine Paxos vote proof

## What it is

This is the bounded vote-level model from the TLA+ Examples Byzantine Paxos
artifact. It records votes and highest ballots for three acceptors and checks
the safety conditions needed for consensus refinement.

## Why it is chosen

The model gives the benchmark an exact upstream task about concurrent ballots,
quorum intersection, recursive vote safety, and refinement. The upstream
configuration checks four non-type invariants plus refinement, and its state
space is small enough for repeated diagnostics. We count it as a semantic
variant in the existing Byzantine Paxos lineage, not as an independent
lineage.

## Immutable sources and licenses

- [Model and proof](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.tla)
- [Finite TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.cfg)
- [Source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md)
- [TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- [TLAPM BSD-2-Clause license](https://github.com/tlaplus/tlapm/blob/fd3988fc4e930565e0fa118158055448673dbcd2/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/a20cc8eb2ee6e7140848ca511040cf283e9d7256/LICENSE)

Every imported file is byte-identical to the file at its recorded commit.
Hidden semantic calibration remains required before official scoring.
