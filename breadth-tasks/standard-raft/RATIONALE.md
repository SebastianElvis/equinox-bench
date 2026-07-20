# Standard Raft

This artifact is a maintained executable model of standard Raft without reconfiguration. It was chosen as a recognizable anchor that can separate basic protocol formalization failures from failures on expert variants.

- Upstream root: [Raft.tla](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/Raft.tla)
- Upstream analysis notes: [README](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/README.md)
- Immutable source revision: [69ad9d6](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)

The package remains `imported`: the checked-in prose focuses on reconfiguration failure histories rather than fully specifying ordinary Raft transitions.
