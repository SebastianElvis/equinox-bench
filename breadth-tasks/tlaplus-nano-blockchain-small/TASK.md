# TLA+ Examples Nano blockchain small model

## What this task is

This task models a finite, historical version of the Nano block lattice. It
combines signed account blocks, per-node ledgers, asynchronous block receipt,
validation, and a bounded model of cryptographic hashes.

## Why it was chosen

- It is a nontrivial distributed storage task outside the usual consensus and
  leader-election families.
- The official TLA+ Examples project supplies the checker root, dependency,
  exact finite config, expected state counts, and an MIT license.
- The model combines cryptographic checks with ordered block histories and
  separate creation and processing steps.
- The three-hash bound finishes quickly enough for repeated diagnostics while
  still reaching creation, broadcast, processing, and hash-exhaustion paths.

This task is source-ready but not semantically calibrated.

## Lineage

Its independent lineage is `historical-nano-block-lattice`.

## References

- [Pinned repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain)
- [MCNano checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/MCNano.tla)
- [Nano protocol model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/Nano.tla)
- [Exact small config](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/MCNanoSmall.cfg)
- [Upstream result manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/manifest.json)
- [MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
