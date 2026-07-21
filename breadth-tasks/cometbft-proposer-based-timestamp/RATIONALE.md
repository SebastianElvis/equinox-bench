# Cometbft Proposer Based Timestamp

## What it is

This package imports CometBFT's proposer-based timestamp model.

## Why it is chosen

It is chosen because it adds Byzantine timestamp logic from a production project.

## References

- [Immutable upstream executable root](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/consensus/proposer-based-timestamp/tla/TendermintPBT.tla)
- [Immutable upstream finite model](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/consensus/proposer-based-timestamp/tla/MC_PBT_3C_1F.tla)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/README.md)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/consensus/proposer-based-timestamp/README.md)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/consensus/proposer-based-timestamp/tla/README.md)
- [Pinned upstream repository](https://github.com/cometbft/cometbft/tree/8715446eae412602c6e5fccd96317452d2943929)

## Artifact and prompt status

The artifact importer copied the root, its locally resolved TLA+ dependency closure, every selected upstream configuration, the cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `prompt_ready`. The operational prompt is reconstructed from
the pinned executable model and accompanying design documentation; imported
upstream bytes remain unchanged. The recovered wrapper fixes three correct
processes, one faulty process, three rounds, and bounded clocks/timestamps.
