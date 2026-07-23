# Cometbft Light Client Verification

## What it is

This package imports CometBFT's light-client verification model.

## Why it is chosen

It is chosen because it covers trust thresholds, validator changes, and faulty peers.

## References

- [Immutable upstream executable root](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/Lightclient_003_draft.tla)
- [Immutable upstream finite model](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/MC4_3_correct.tla)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/README.md)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/README.md)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/README.md)
- [Pinned upstream repository](https://github.com/cometbft/cometbft/tree/8715446eae412602c6e5fccd96317452d2943929)

## Artifact and prompt status

The artifact importer copied the root, its locally resolved TLA+ dependency closure, every selected upstream configuration, the cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `prompt_ready`. The operational prompt is reconstructed from
the pinned executable model and accompanying design documentation; imported
upstream bytes remain unchanged. The recovered wrapper fixes four nodes and
heights 1 through 3 without benchmark-authored values.
