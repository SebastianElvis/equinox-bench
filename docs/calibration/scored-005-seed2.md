# Scored task 5 seed-2 frontier calibration

Date: 2026-07-20

Frozen task digest:
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.

Claude Code 2.1.214 ran `claude-fable-5` through the official offline
`tlabench run-agent` workflow with seed 2, eight CPUs, 16 GB RAM, a
2,700-second generation limit, a 250,000-token official limit, and a
100-tool-call limit. The post-generation evaluator was pinned to
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
Subsequent resource inspection found that Docker Desktop exposed only
8,321,515,520 bytes during these pre-attestation runs. They are therefore
diagnostic-only under the current fail-closed policy and must be rerun for an
official score.

## Claude Code / Fable 5 result

- 296,939 metered tokens, 9 tool calls, and 826.801 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json`
- historical token-limit failure; no semantic score was possible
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
- historical token-limit failure under post-hoc token enforcement
- only package/build passed; the other nine gate families failed
- execution passed 1/3 checks, positive inclusion 9/28, negative exclusion
  22/23, and liveness 9/14
- 43,375 aggregate distinct states from completed exhaustive checks

The gate profile exactly matches the independently generated seed-1 Sol
submission even though its package digest differs. This is strong early
evidence that the task is both resource-hard and semantically discriminating
for Sol, rather than a one-seed accident.

One curator Docker golden briefly overlapped a portion of the original scoring
window before it was stopped. A later isolated networkless replay reproduced
the task digest, submission digest, every gate count, and the 43,375-state
aggregate exactly: package/build 1/1, execution 1/3, non-vacuity 2/3, positive
inclusion 9/28, negative exclusion 22/23, under-specification 1/2,
over-specification 0/2, safety 0/2, liveness 9/14, and robustness 1/3.

The replay itself ran before Docker Desktop was reconfigured and was therefore
also limited to 8,321,515,520 effective bytes. It is valid semantic
reproduction, not an official resource-attested trajectory. Its result hash is
`sha256:ef08cb36f76ef8ead2676cdda9ee503af77deefe607dfce9f7d9b7c2998f66db`.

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

## Resource-attested Fable rerun

The first post-attestation seed-2 launch ended after 147,191 verified tokens,
seven tool calls, and 525.719 seconds because the provider closed the
response mid-stream. Claude Code reported `terminal_reason: api_error` and
“Connection closed mid-response.” The runner correctly classified this as an
ineligible provider transport failure. Its preserved evidence hashes are:

- `run.json`:
  `sha256:faac7e821bde3937bbc68fc85c7681f49c351f8f9e6d40361cc43043df04b606`
- `trajectory.jsonl`:
  `sha256:092c9c7da405aef2286c3ffdf834f850a58ccf45ff6e871bc76693ce671adda4`
- empty `stderr.log`:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

The immediate same-seed retry now occupies the official slot. Its preflight
recorded 10 effective CPUs and 17,250,099,200 effective bytes against the
requested 8 CPUs and 17,179,869,184 bytes. Fable 5 used 303,187
runtime-metered tokens, eight tool calls, and 803.640 seconds before official
per-invocation enforcement terminated it without `submission.json`. This is
an eligible token-limit and invalid-package failure with no semantic score.

- Attested retry `run.json`:
  `sha256:b6151ee106edd1536a9a146a0a156050405d9cdee1cd2d3271272107fd975e8c`
- Attested retry `trajectory.jsonl`:
  `sha256:fa9b2f1c0825cfb55d81eecee7b8587374560d3ce00e36140464746b8b618e47`
- Attested retry empty `stderr.log`:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

Together with attested seeds 1 and 3, this establishes Fable 5's first
verified three-run task score: 0% mean pass@1 on `scored-005`. All three
eligible attempts exhausted the token budget without a valid package.
