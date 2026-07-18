# Curator fact sheet: failover checkpoint coordination

## Source facts

- Artifact: official TLA+ Examples `CheckpointCoordination`, MIT license:
  https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CheckpointCoordination
- Technical narrative and twelve-step optimization counterexample:
  https://ahelwer.ca/post/2023-04-05-checkpoint-coordination/
- Production lineage: Azure RingMaster:
  https://github.com/Azure/RingMaster

## Preserved semantics

- The chosen request log is durable while execution counters and local lease
  state are volatile across crash.
- Election requires a completely caught-up candidate and clears checkpoint
  permission.
- Issuance updates the leader's lease before it necessarily executes the
  corresponding log entry.
- A nonleader derives permission only by executing an unexpired request that
  names itself.
- A completed checkpoint publishes evidence greater than its lease index.
- Recovery restarts execution at the latest checkpoint boundary.
- A lease can be replaced only after timeout or durable completion evidence.
- There is at most one possible or active checkpoint creator.

## Required known-bad discriminator

Mutant `leader-target-is-replaceable` adds the condition
`leaseTarget[leader] = leader` to the lease replacement rule. A distinguishing
trace elects one node, issues a lease to a second, crashes the first, executes
the request at the second, elects that second node, then tries immediately to
issue a lease to a third. The correct model rejects that issuance; the mutant
admits it and can eventually grant two nodes checkpoint permission after
crash/recovery and replay.

## Curation classification

- Domain: distributed storage/coordination
- Difficulty: expert
- Provenance: artifact-backed
- Fault dimensions: crash/recovery and partition/repair
- Temporal dimension: weak fairness for recovery, repair, propagation,
  execution, checkpoint start/finish, and election
