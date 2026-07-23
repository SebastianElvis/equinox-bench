# KAME thread-epoch seqlock reclamation: Fable 5 seed 1

## Result

This is selected-task calibration evidence, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, used 257,705
runtime-metered tokens in 672.962 seconds and four tool calls. The runner
terminated it between invocations at the mandatory 250,000-token limit, so
`agent_completed`, `budget_compliant`, and `eligible_for_official_score` are
false; `official_pass` and `semantic_score` remain null.

The run produced a SANY-clean `Solution.tla`. Both bounded refinement
directions then found an initial-state mismatch. The candidate represents
several zero-based functions as one-based tuples and initializes `chunkSpan`
and `backOff` to `Null` rather than the oracle's zero-valued functions. TLC
therefore violates `SemanticAgreement` while computing initial states in both
directions. This is a genuine bounded semantic mismatch in addition to the
mandatory token failure; it is not a capacity or evaluator failure.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `88907100af87ba25aeffeeb57ba12c5a7c79806899822cdd9167e6c1972f97f2`
- `semantic-small.json`: `f369de558fbf6a2e0bbeed91d8cecfdba88f36a4afd33d43f6d014b618d58c8a`
- `trajectory.jsonl`: `1dca8b9f79d1eb1f31a6ab67193b763ef9fd23dfad3f9c44cb81629c5c58e07e`
- `Solution.tla`: `467b21e27e5ad6dc79e1948737562b5c980c387d9bb5ea7bdb09f73c562383c7`
- batch result: `531f8f9305927a08dc66bc5ad83d92318c1c74b9fa212a3dfae57ea4db4fec82`

