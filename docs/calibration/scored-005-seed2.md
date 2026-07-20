# Scored task 5 seed-2 frontier calibration

Date: 2026-07-20

Frozen task digest:
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.

Claude Code 2.1.214 ran `claude-fable-5` through the official offline
`tlabench run-agent` workflow with seed 2, eight CPUs, 16 GB RAM, a
2,700-second generation limit, a 250,000-token official limit, and a
100-tool-call limit. The post-generation evaluator was pinned to
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

## Claude Code / Fable 5 result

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

## Codex / GPT-5.6 Sol result

Codex CLI 0.142.5 ran `gpt-5.6-sol` under the same public task, seed, resource
contract, sandbox profile, and pinned evaluator image.

- 7,578,458 verified tokens, 30 tool calls, and 2,476.678 seconds
- a valid direct-TLA+ submission with digest
  `sha256:b6756eab4a01f501961bbd3c323ea7deebf4ab18ab27e35e20523e56958265fa`
- eligible official failure under post-hoc token enforcement
- only package/build passed; the other nine gate families failed
- execution passed 1/3 checks, positive inclusion 9/28, negative exclusion
  22/23, and liveness 9/14
- 43,375 aggregate distinct states from completed exhaustive checks

The gate profile exactly matches the independently generated seed-1 Sol
submission even though its package digest differs. This is strong early
evidence that the task is both resource-hard and semantically discriminating
for Sol, rather than a one-seed accident.

One curator Docker golden briefly overlapped a portion of the seed-2 scoring
window before it was stopped. The affected score is therefore provisional
until an isolated networkless replay reproduces its digests and gate verdicts;
the official resource failure itself is unaffected because verified token
usage is over thirty times the limit.

## Evidence hashes

Fable:

- run JSON:
  `sha256:aec4cdf40c73dd10daa3e4a5de5b970d7d6e654ca4c7fff7f876693d726e799b`
- trajectory:
  `sha256:faa8d0a1ec1b40b1047facb254e0268b701b27b8418dd12f3773f365ecde8f79`
- empty stderr log:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

Sol:

- run JSON:
  `sha256:c4bcee9e02403649d020b84da44bfc6f5d66deb7143eb87560f983211a92e098`
- trajectory:
  `sha256:26951f3dd6ba8c49f3ca9aa6a15a8125de32fdf1ed40f7a026722a14ea518b4a`
- stderr log:
  `sha256:846da7267f0bb9b1129c151f90f187788ad345db800be341a5615266c103796e`

The raw trajectories, run manifests, generated workspaces, and logs remain
under the ignored local `results/baselines/` evidence store.
