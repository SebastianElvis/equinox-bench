# Kafka KRaft pre-vote and reconfiguration

This artifact models KIP-996 pre-vote together with KRaft replication and voter reconfiguration. It was chosen for its interaction of safety, liveness, partitions, crashes, and dynamic membership.

- Upstream root: [kraft_kip_996.tla](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kraft/kip_996/kraft_kip_996.tla)
- Upstream protocol notes: [README](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kraft/kip_996/README.md)
- Immutable source revision: [823615e](https://github.com/Vanlightly/kafka-tlaplus/tree/823615e8a0962d0160c11d9affb2576c56b7c054)

The package remains `imported`: the local README defers core pre-vote mechanics to an external KIP, so it is not yet a self-contained NL task.
