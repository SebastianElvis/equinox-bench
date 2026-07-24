# Raft persistence and fsync

This artifact models the ordering between Raft protocol steps and durable filesystem synchronization. It was chosen for persistent/recoverable distributed behavior that ordinary in-memory Raft abstractions omit.

- Upstream root: [RaftFsync.tla](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/raft-and-fsync/RaftFsync.tla)
- Upstream project: [Raft TLA+ models](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)
- Immutable source revision: [69ad9d6](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)

The package remains `imported`: its prose has not yet passed the independent NL reconstruction sufficiency audit.
