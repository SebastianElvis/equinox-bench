# Dual writes with vector clocks

## What it is

This task models two clients that write independently to a database and a
cache. Each destination has its own FIFO queue. Vector clocks record causal
relationships between client, database, and cache events.

The model deliberately exposes a dual-write race: the two stores can process
the clients in different orders and finish with different values.

## Why it is chosen

The task tests logical-clock formalization inside a real distributed
consistency failure. It combines vector-clock increment and merge operations,
FIFO message delivery, per-process fairness, acknowledgements, and a temporal
eventual-consistency claim. The configured counterexample is useful evidence
that an agent preserved the source race instead of silently repairing it.

It is placed in the clocks category because vector-clock causality is explicit
state and changes on every send and receive. The application is also a storage
consistency problem, so this category assignment should remain visible in
later dataset review.

## References

- [Immutable executable PlusCal/TLA+ root](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/vector_clock/dual_writes_vector_clock.tla)
- [Immutable TLC configuration](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/vector_clock/dual_writes_vector_clock.cfg)
- [Immutable source explanation](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/README.md)
- [Pinned primary repository](https://github.com/Alexander-N/tla-specs/tree/e17070a97205ced3b306bfb80268517781578b7c)
- [Primary MIT license](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/LICENSE)
- [Pinned CommunityModules JSON module](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules/Json.tla)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)
- [Original dual-write discussion](https://martin.kleppmann.com/2015/05/27/logs-for-data-infrastructure.html)

## Artifact and prompt status

The importer copied the PlusCal/TLA+ root, original finite TLC configuration,
source documentation, both licenses, and the exact JSON module byte-for-byte.
`breadth-task.yaml` records every immutable path and hash. `PROMPT.md` keeps
the original race, FIFO communication, vector-clock updates, control flow,
fairness, and temporal property.

The original configuration runs with the pinned TLA+ tools and the imported
JSON dependency. TLC generates 325 states, finds 201 distinct states, and
reports the source's intended temporal counterexample after 17 transitions,
followed by stuttering. The final database and cache values differ. This is an
expected semantic result, not an evaluator or packaging failure.
