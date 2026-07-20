# practical-smr-multipaxos

## What it is

Specify practical MultiPaxos as state-machine replication. Servers replicate a log of command instances, process client reads and writes, reach an explicit termination condition, and preserve a client-visible linearizability property. Quorum handling and reply/commit processing must remain separate protocol steps.

## Why it is chosen

The source intentionally tracks a realistic implementation structure, contains explicit client operations and log replication, and documents quorum and reply mutations that expose both safety and liveness errors.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos-SMR/MultiPaxos_MC.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos-SMR/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Replicas, Writes, Reads, MaxBallot`
- variables: `msgs, node, pending, observed, pc`
- detected Init/Next/Spec-family definitions: `Init, InitPending, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `prompt_ready`: the local upstream prose provides enough operational detail for this breadth-pass draft. Hidden semantic tests are not attached.
