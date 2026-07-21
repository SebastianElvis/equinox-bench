# one-shot-primary-backup-replication

## What it is

This is an executable model of one client writing one value through a
crash-stop primary to backup replicas. It models FIFO messages, asynchronous
failure notification, changing membership views, retry through a new primary,
and response collection before completion.

## Why it is chosen

The task is small enough for fast exhaustive checking but still combines
replication, crashes, messages, membership views, and client retry. Its
agreement property checks the important result after client success. The
upstream project supplies the complete model, finite config, property, prose,
and license. We add no protocol behavior, bounds, or invariants.

## References

- [Pinned repository](https://github.com/danwt/demo-primary-backup-replication/tree/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c)
- [Executable model](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.tla)
- [TLC configuration](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.cfg)
- [Protocol documentation](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/README.md)
- [GPL-3.0 license](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/LICENSE)

## Artifact and prompt derivation

The importer copied the root, config, README, and license byte-for-byte. The
manifest records every upstream path and SHA-256 digest. The prompt paraphrases
only the pinned source and keeps its exact public names.
