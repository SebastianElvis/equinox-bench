# Disk Paxos

## Summary

Disk Paxos is a one-decree consensus protocol in which processors communicate
through per-processor blocks on shared disks. It preserves agreement across
processor failures without requiring processors to retain local stable state.

## Why selected

The task composes consensus recovery, persistent versus volatile state,
single-writer ownership, per-disk write-before-read ordering, intersecting
disk quorums, and historical safety after output erasure. It catches models
that merely encode ordinary message-based Paxos, combine different read and
write quorums, reset persistent blocks on failure, recover the wrong block
field, overwrite an adopted value on a restart, or state unsupported
unconditional liveness.

## Key semantic discriminators

- persistent per-owner disk blocks versus volatile processor state;
- recovery from a quorum of the owner's own blocks;
- the precise maximum-`bal` recovery rule;
- disjoint ballot ownership and strictly fresh restarts;
- whole-block persistence of `mbal`, `bal`, and `inp`;
- write-before-read ordering on each completed disk;
- one same quorum completing both write and all-owner reads;
- highest accepted ballot adoption;
- historical agreement and validity across output-erasing failures; and
- conditional stable-leader progress with per-operation weak fairness.

## Provenance

The prompt and oracle are independently written from the primary paper and an
audited, pinned MIT-licensed community transcription. The transcription is not
an original Lamport source and contains a known union-versus-intersection typo
that this task corrects.

## References

- Eli Gafni and Leslie Lamport, [*Disk Paxos*](https://doi.org/10.1007/s00446-002-0070-8),
  Distributed Computing 16(1), 2003.
- [Author-hosted paper](https://lamport.azurewebsites.net/pubs/disk-paxos.pdf).
- [Lamport bibliography entry](https://lamport.azurewebsites.net/pubs/pubs.html#disk-paxos).
- [Pinned TLA+ Examples Disk Paxos directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos).
- [Pinned community `DiskSynod.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/DiskSynod.tla).
- [Pinned artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/README.md).
- [Pinned MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md).

Archived audit inputs:

- `docs/related-work/2003-gafni-lamport-disk-paxos-distributed-computing.pdf`
  (internal research copy; Springer copyright);
- `docs/related-work/2003-gafni-lamport-disk-paxos.RIGHTS.md`;
- `docs/related-work/2019-tlaplus-examples-diskpaxos-DiskSynod.MIT.tla`; and
- `docs/related-work/2019-tlaplus-examples-diskpaxos.MIT.LICENSE.md`.

## Review status

Source semantics and licenses have been audited. Independent blind
reconstruction and release signoff remain required.
