# Pinned TLA+ Examples Disk Paxos index

- Repository revision:
  [`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
- Disk Paxos directory:
  [`specifications/diskpaxos`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos)
- README:
  [`README.md`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/README.md)
- Precise disk protocol:
  [`DiskSynod.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/DiskSynod.tla)
- High-level disk protocol:
  [`HDiskSynod.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/HDiskSynod.tla)
- Abstract Synod refinement target:
  [`Synod.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/Synod.tla)
- Repository license:
  [MIT](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)

The README states that the TLA+ files were manually transcribed from the paper
because the original source files could not be found. They are evidence for an
audited reconstruction, not original author artifacts.

Audit warning: the pinned `DiskSynod.tla` generic assumption uses
`S \cup T # {}` where the paper requires quorum intersection
`S \cap T # {}`. The benchmark oracle uses intersection.
