# Scored task 5 seed-2 Fable calibration

Date: 2026-07-20

Frozen task digest:
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.

Claude Code 2.1.214 ran `claude-fable-5` through the official offline
`tlabench run-agent` workflow with seed 2, eight CPUs, 16 GB RAM, a
2,700-second generation limit, a 250,000-token official limit, and a
100-tool-call limit. The post-generation evaluator was pinned to
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

## Result

- 296,939 metered tokens, 9 tool calls, and 826.801 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json`
- eligible official failure; no semantic score was possible
- the run manifest marks usage verification false, so the token count is
  runtime-metered evidence rather than independently verified billing usage

This independently reproduces seed 1 on the same frozen task: both Fable runs
exhausted the official token budget after nine tool calls and produced no
scoreable package. It is evidence of resource hardness, but it does not by
itself establish semantic hardness because neither run yielded a candidate
specification.

## Evidence hashes

- run JSON:
  `sha256:aec4cdf40c73dd10daa3e4a5de5b970d7d6e654ca4c7fff7f876693d726e799b`
- trajectory:
  `sha256:faa8d0a1ec1b40b1047facb254e0268b701b27b8418dd12f3773f365ecde8f79`
- empty stderr log:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

The raw trajectory, run manifest, generated workspace, and logs remain under
the ignored local `results/baselines/` evidence store.
