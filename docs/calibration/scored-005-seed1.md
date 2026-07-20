# Scored task 5 seed-1 frontier calibration

Date: 2026-07-19

Frozen task digest:
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.

Both agents ran through the official offline `tlabench run-agent` workflow
with seed 1, eight CPUs, 16 GB RAM, a 2,700-second generation limit, a
250,000-token official limit, and a 100-tool-call limit. Post-generation
scoring used the networkless evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers. Both attempts are eligible failures in the official
denominator.

## Claude Code / Fable 5

- Claude Code 2.1.214 with `claude-fable-5`
- 289,258 reported tokens, 9 tool calls, and 831.897 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json`; no semantic score was possible

This is a resource failure with semantic quality unknown.

## Codex / GPT-5.6 Sol

- Codex CLI 0.142.5 with `gpt-5.6-sol`
- 6,220,200 verified tokens, 37 tool calls, and 2,228.667 seconds
- completed a valid direct-TLA+ package, then failed the official post-hoc
  token check
- submission digest:
  `sha256:43ef3706d63c85bc447ef1caabcc6f426144215c8ec9315062804c017f38e3a7`

| Gate | Verdict | Checks |
|---|---|---:|
| Package/build | pass | 1/1 |
| Execution | fail | 1/3 |
| Non-vacuity | fail | 2/3 |
| Positive inclusion | fail | 9/28 |
| Negative exclusion | fail | 22/23 |
| Under-specification | fail | 2/3 |
| Over-specification | fail | 1/2 |
| Safety | fail | 1/2 |
| Liveness/fairness | fail | 9/14 |
| Robustness | fail | 2/3 |

Sol therefore has both a resource failure and a broad semantic failure. It
admitted one near-miss, omitted most intended positive behavior, failed both
directions of the bounded behavioral contract, and did not satisfy the hidden
safety and liveness suites. Small, medium, and temporal stages also exposed
state-space/resource failures, so gate-level semantic misses—not elapsed time
alone—are the reliable hardness signal. The official networkless scorer
explored 4,970,461 aggregate distinct states across its completed checks.

## Evidence hashes

- Claude run JSON:
  `sha256:888cf961162c93f1b07cdd1d0947deb4d200c82c643b1921cc3c100e0f884179`
- Claude trajectory:
  `sha256:d6005f3f38af28cae07a125f9a0f162cb6449266d1b9350ebbda0459f900842b`
- Codex run JSON:
  `sha256:f07e3bf92bc848a994a2b642787f931ceae0e0480f8b14c633f9555e539974e7`
- Codex trajectory:
  `sha256:bcfa1c1b12e9c05e359bf0e942cf1ff7a716c71d04bb00742a734a05818c1b78`

The raw trajectories, run manifests, stderr logs, and generated workspaces
remain under the ignored local `results/baselines/` evidence store. This
original run predated Docker resource attestation and is retained only as
diagnostic history.

## Resource-attested Fable rerun

The post-attestation Fable seed-1 rerun now occupies the official seed slot.
The runner recorded 10 effective CPUs and 17,250,099,200 effective bytes
against the requested 8 CPUs and 17,179,869,184 bytes before launching Claude
Code 2.1.214. Fable 5 used 256,031 runtime-metered tokens, seven tool calls,
and 718.610 seconds. Official per-invocation enforcement terminated it with
`termination_reason: token_limit` before it produced `submission.json`.

This is an eligible token-limit and invalid-package failure with no semantic
score. Terminal provider usage is unavailable because the agent was killed
between invocations (`usage_verified: false`), as permitted by the published
Claude accounting rule.

- Attested `run.json`:
  `sha256:90ec17995c286615c860e5b50ac9abef8fceb1b8f988f84cef3a519391dd2ef5`
- Attested `trajectory.jsonl`:
  `sha256:f4e27ada78f70f29ea8588c8964160c59b0852357b7e0b70b1ee92e6716dc32a`
- Attested empty `stderr.log`:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
