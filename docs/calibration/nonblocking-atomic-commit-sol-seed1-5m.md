# Nonblocking atomic commit: Sol seed 1 at five million tokens

This is an early diagnostic, not an official benchmark score.

Codex CLI 0.144.6 with `gpt-5.6-sol` completed in 892.445 seconds. It used
2,585,482 measured tokens and 22 tool calls. The run stayed within the
5,000,000-token, 90-minute, 300-call, 8-CPU, and 16-GiB limits.

The candidate passes SANY and exhausts its own TLC configuration with 4,700
distinct states at depth 19. All 15 candidate action labels are reached. This
is only a build and execution diagnostic.

The first semantic attempt exposed an evaluator binding error: the prompt
requires `InitNB` and `progNNB`, but the candidate side of the old contract
looked for generic `Init` and `Next`. The corrected contract binds the exact
prompt names. With that correction, both bounded behavioral directions are
assessed and both find a mismatch in the initial state. The candidate changed
observable record field names, so its `participant` and `coordinator` values
are not equal to the pinned upstream values.

The result is therefore:

- generation completed within the generous budget;
- package, SANY, TLC, action coverage, and basic non-vacuity passed;
- bounded semantic equivalence failed in both directions;
- no official pass or score was assigned.

The corrected diagnostic is
[`frontier-diagnostic-nonblocking-atomic-commit-codex-seed1-v2.json`](../../registry/frontier-diagnostic-nonblocking-atomic-commit-codex-seed1-v2.json).
Its linked semantic sidecar preserves the complete bounded evaluator result.
