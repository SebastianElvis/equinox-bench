# Scored task 4 seed-1 frontier calibration

Date: 2026-07-20

Frozen task digest:
`sha256:ca20e999b9480ae61016a02c4985e80523dedf8315acdf169ab76efc5723ae0d`.

Both agents ran through the official offline `tlabench run-agent` workflow
with seed 1, eight CPUs, 16 GB RAM, a 2,700-second wall limit, a
250,000-token official limit, and a 100-tool-call limit. Both attempts are
eligible failures in the official denominator.

This calibration supersedes the historical seed-1 run at `f696...`, whose
task package no longer matched the committed directory. No old result was
relabeled: the 40 traces, 14 mutants, direct TLA+, genuine PlusCal, and
candidate-property counterfactuals were all refrozen before these runs.

## Claude Code / Fable 5

- Claude Code 2.1.214 with `claude-fable-5`
- 320,314 runtime-metered tokens, 8 tool calls, and 737.968 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json`; no semantic score was possible
- the manifest marks usage verification false

This is an official resource failure. Because no candidate package exists, it
does not establish semantic failure.

## Codex / GPT-5.6 Sol

- Codex CLI 0.142.5 with `gpt-5.6-sol`
- 2,574,692 verified tokens, 25 tool calls, and 891.132 seconds
- completed a valid direct-TLA+ package, then failed the official post-hoc
  token check
- submission digest:
  `sha256:00a1e358cbe62bb68cf216ef8a5e0d74ced2b9f3e29d911d3d165f62383ab483`

| Gate | Verdict | Checks |
|---|---|---:|
| Package/build | pass | 1/1 |
| Execution | fail | 0/3 |
| Non-vacuity | pass | 3/3 |
| Positive inclusion | pass | 22/22 |
| Negative exclusion | fail | 19/21 |
| Under-specification | pass | 2/2 |
| Over-specification | fail | 0/2 |
| Safety | fail | 2/3 |
| Liveness/fairness | fail | 5/7 |
| Robustness | fail | 1/3 |

Sol therefore has both a resource failure and a broad semantic failure. It
admits every intended positive trace but also admits two distinguishing
near-misses, accepts behavior outside the bounded oracle, misses one safety
diagnostic and two liveness checks, and fails two of three robustness checks.

An isolated replay in the pinned networkless image exactly reproduced the task
digest, submission digest, all gate verdicts, and the 245-state aggregate.

## Evidence hashes

- Claude run JSON:
  `sha256:63573355724546a72110166e8baec159d2013ca678b0a766b1a7519bb259474a`
- Claude trajectory:
  `sha256:df7936b6ecfff36a5ac5457f0a9d333795250be2fb5921a4163be253abbe645d`
- Codex run JSON:
  `sha256:b62a235f436bcd8b94522e6b883073c1c1defdce7c8e23fb2e652d6e02abad90`
- Codex trajectory:
  `sha256:a5d09ab4babff953102003e91e1555276df6c95bdd1f79af1ae3c6f60adb098a`
- independent Docker rescore:
  `sha256:b49a22baafb42f8f4982f96087ed677ea3e29566f5ae83cb8698a119bba8b6d2`

The raw trajectories, run manifests, generated workspaces, and isolated
rescore remain under the ignored local `results/baselines-ca20/` evidence
store.
