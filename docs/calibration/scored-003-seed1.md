# Scored task 3 seed-1 frontier calibration

Date: 2026-07-20

Frozen task digest:
`sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.

The agents use the official offline `tlabench run-agent` workflow with seed 1,
eight CPUs, 16 GB RAM, a 2,700-second generation limit, a 250,000-token
official limit, and a 100-tool-call limit. Post-generation scoring uses the
networkless evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers.

## Claude Code / Fable 5

- Claude Code 2.1.214 with `claude-fable-5`
- 254,777 reported tokens, 7 tool calls, and 2,394.622 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json` or any other submission file
- eligible official failure; no semantic score was possible

This is evidence of resource hardness only. Because there is no candidate
package to score, it is not evidence that Fable's attempted model was
semantically wrong.

## Codex / GPT-5.6 Sol

- Codex CLI 0.142.5 with `gpt-5.6-sol`
- 3,949,498 verified tokens, 22 tool calls, and 1,456.419 seconds
- completed a valid direct-TLA+ package, then failed the official post-hoc
  token check
- submission digest:
  `sha256:ee8f9b4a4b204b813cf00da48163074c788dbdba6879f6910a7bd39f9f164b6a`

| Gate | Verdict | Checks |
|---|---|---:|
| Package/build | pass | 1/1 |
| Execution | fail | 0/3 |
| Non-vacuity | fail | 19/20 |
| Positive inclusion | pass | 25/25 |
| Negative exclusion | fail | 19/21 |
| Under-specification | pass | 1/1 |
| Over-specification | fail | 0/2 |
| Safety | fail | 1/2 |
| Liveness/fairness | fail | 0/1 |
| Robustness | fail | 0/1 |

The submission includes every intended trace in the hidden positive basis, but
admits two distinguishing near-misses and behavior outside the bounded oracle.
It also misses one required action, fails the authoritative safety and
liveness checks, and does not survive the robustness scope. This is both an
official resource failure and a broad semantic failure.

An isolated replay in the pinned networkless image exactly reproduced the task
digest, submission digest, all gate verdicts, and 9,967 aggregate distinct
states.

## Evidence hashes

- Claude run JSON:
  `sha256:efd0e3ab6784df36d6b734bb69f8c65ced2299d8b1a2f999158f7c85a00d1884`
- Claude trajectory:
  `sha256:82fdd4026a98c496651413098e945e2f4233c01bf641891fb03a10abad9ef8f4`
- Codex run JSON:
  `sha256:42698915e2134c7b0815d933911d50eec8b570146ec315cc0308ba87e2c8095d`
- Codex trajectory:
  `sha256:f54d92de1e0ed7c54e0c364554843518a2b87f1953ab55a6b3c21a8425876c9d`
- isolated Docker rescore:
  `sha256:4715763a64900ef6fbb9188e0a7273e3da6a5b8a2e39cbfa35a24650762cc62d`

The raw trajectories, run manifests, stderr logs, generated workspaces, and
isolated rescore remain under the ignored local `results/baselines/` evidence
store.
