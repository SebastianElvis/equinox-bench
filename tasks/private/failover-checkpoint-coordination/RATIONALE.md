# Failover checkpoint coordination over a replicated log

## Summary

This expert task asks an agent to reconstruct a bounded checkpoint-coordination
protocol in which majority-replicated lease requests choose exactly one
checkpoint creator across leader changes, crashes, recovery, partitions,
timeouts, and completion evidence.

## Why selected

The task is grounded in a production failure mode rather than a textbook
toy. Its central invariant depends on an interaction among durable replicated
state, volatile per-node state, leader election, request execution order,
checkpoint recovery, and the precise condition under which a leader may
replace an old lease. The published model found a subtle twelve-step
counterexample to an apparently plausible optimization: a newly elected
leader cannot replace an outstanding lease merely because that lease names
itself. That counterexample is retained as a mandatory negative witness and
mutant discriminator.

The benchmark abstraction keeps the artifact's difficult semantic structure
but bounds the chosen log and number of injected faults. The primary
three-node/two-lease configuration exhausts in well under two minutes.

## Key semantic discriminators

- Durable request prefixes survive crashes while execution counters and lease
  permissions do not.
- Election requires both log catch-up and execution catch-up.
- A leader records a newly issued lease before local log execution catches up.
- Timeout and durable completion evidence are the only ways to replace a live
  outstanding lease.
- A recovered node resumes at the latest checkpoint boundary and can replay a
  durable suffix.
- Neither a role change nor failure of the old target proves lease completion.
- Checkpoint permission is unique and cannot belong to the current leader.

## Provenance

The source is the MIT-licensed `CheckpointCoordination` specification in the
official TLA+ Examples corpus, pinned to commit
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. Its manifest records both a
successful model and a deliberately incorrect optimization with a safety
counterexample. The protocol was extracted from checkpoint coordination in
the production Azure RingMaster service.

The private prompt removes all original names and citations. The oracle is a
new bounded presentation of the artifact's semantics, but because executable
source transitions, invariants, configurations, and the published
counterexample directly ground it, it is classified as `artifact_backed`.

## License

The pinned source artifact is MIT-licensed. Newly authored benchmark prose and
the bounded oracle follow the benchmark repository's documented licensing
policy.

## References

- Pinned official TLA+ Examples artifact (MIT):
  https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CheckpointCoordination
- Andrew Helwer, *Coordinating Durable State in Distributed Systems*:
  https://ahelwer.ca/post/2023-04-05-checkpoint-coordination/
- Azure RingMaster source:
  https://github.com/Azure/RingMaster
- Microsoft Research, Replicated State Library:
  https://github.com/Azure/RSL

## Local archival record

The primary technical report/blog is archived at
`docs/related-work/2023-helwer-checkpoint-coordination.html` with SHA-256
`41c4c5223048ddb446e0518fd46daa9c8fdface873c401d55a19b1e025af1140`.
The artifact and its manifest reference this author post as the primary design
report; they do not identify a separate paper or formal technical report for
this protocol.
The pinned executable artifact is vendored at
`curation/sources/tlaplus-examples/specifications/CheckpointCoordination/`.
