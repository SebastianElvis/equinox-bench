# Raft joint-consensus reconfiguration

This artifact models Raft membership changes using joint consensus. It was chosen for its overlapping-quorum phases and its documented stale-identity split-brain histories.

- Upstream root: [RaftWithReconfigJointConsensus.tla](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/RaftWithReconfigJointConsensus.tla)
- Upstream analysis and histories: [README](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/README.md)
- Immutable source revision: [69ad9d6](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)

The package remains `imported`: the histories are valuable oracle evidence, but the prose is not a complete standalone transition specification.
