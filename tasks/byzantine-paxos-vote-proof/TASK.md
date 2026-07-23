# Byzantine Paxos vote proof

## What this task is

This task asks an agent to reconstruct the bounded voting layer used by the
TLA+ Examples Byzantine Paxos proof. Acceptors raise ballots and cast safe
votes under intersecting quorum rules.

## Why it was chosen

- It is a small but semantically rich consensus proof layer.
- The exact source checks four voting invariants and refinement to an abstract
  consensus model.
- Its finite state graph completes quickly, so it is useful for early agent
  evaluation and evaluator debugging.
- It is a distinct semantic surface from the other Byzantine Paxos tasks, but
  it remains part of the same lineage.

This package is source-ready. Hidden bidirectional semantic calibration is a
separate required step.

## Source diagnostic

The unchanged finite configuration completed with 318,877 generated states,
6,962 distinct states, and depth 15. SANY, TLC, the required API, and basic
non-vacuity passed. TLC's coverage output does not give a named count for the
translated `acceptor(self)` action, so the simple evaluator records required
action reachability as unresolved. This is evaluator/source infrastructure;
the package does not change the upstream action to work around it.

## References

- [Pinned repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos)
- [Executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.tla)
- [Finite configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.cfg)
- [Abstract consensus dependency](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/Consensus.tla)
- [TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- [Pinned TLAPM library](https://github.com/tlaplus/tlapm/tree/fd3988fc4e930565e0fa118158055448673dbcd2/library)
- [Pinned CommunityModules files](https://github.com/tlaplus/CommunityModules/tree/a20cc8eb2ee6e7140848ca511040cf283e9d7256/modules)
