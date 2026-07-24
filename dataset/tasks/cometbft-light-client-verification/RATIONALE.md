# Cometbft Light Client Verification

## Summary

This package imports CometBFT's light-client verification model.

## Why selected

It is chosen because it covers trust thresholds, validator changes, and faulty peers.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | a bounded source execution is not recorded. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: a bounded source execution is not recorded.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The artifact importer copied the root, its locally resolved TLA+ dependency closure, every selected upstream configuration, the cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `prompt_ready`. The operational prompt is reconstructed from
the pinned executable model and accompanying design documentation; imported
upstream bytes remain unchanged. The recovered wrapper fixes four nodes and
heights 1 through 3 without benchmark-authored values.

**References.**

- [Immutable upstream executable root](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/Lightclient_003_draft.tla)
- [Immutable upstream finite model](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/MC4_3_correct.tla)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/README.md)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/README.md)
- [Immutable upstream documentation](https://github.com/cometbft/cometbft/blob/8715446eae412602c6e5fccd96317452d2943929/spec/light-client/verification/README.md)
- [Pinned upstream repository](https://github.com/cometbft/cometbft/tree/8715446eae412602c6e5fccd96317452d2943929)
