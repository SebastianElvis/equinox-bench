# KRaft pull-based replication

This artifact adapts pull-based Raft mechanics to Kafka's KRaft setting. It was chosen to cover implementation-shaped consensus behavior and to contrast directly with the generic pull-Raft root.

- Upstream root: [KRaft.tla](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/pull-raft/KRaft.tla)
- Upstream project: [Raft TLA+ models](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)
- Immutable source revision: [69ad9d6](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)

The package remains `imported`: its prose has not yet passed the independent NL reconstruction sufficiency audit.
