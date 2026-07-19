# Scored task 4 seed-1 frontier calibration

Date: 2026-07-19

Frozen task digest:
`sha256:f696b7c64ba5b001cdb54cd1068373e330e05af3370eb0bd726e05f72c160640`.

Both agents ran through the official offline `tlabench run-agent` workflow
with seed 1, eight CPUs, 16 GB RAM, a 2,700-second wall limit, a
250,000-token official limit, and a 100-tool-call limit. Both attempts are
eligible failures in the official denominator.

## Claude Code / Fable 5

- Claude Code 2.1.214 with `claude-fable-5`
- 267,328 reported tokens, 9 tool calls, and 525.914 seconds
- terminated at the token limit with process exit `-9`
- did not create `submission.json`; no semantic score was possible

This is a resource-only failure with semantic quality unknown.

## Codex / GPT-5.6 Sol

- Codex CLI 0.142.5 with `gpt-5.6-sol`
- 6,121,542 verified tokens, 49 tool calls, and 1,830.367 seconds
- completed a valid direct-TLA+ package, then failed the official token limit
- submission digest:
  `sha256:a9aedf499929c3da41a49050a58b0dcdf2ad87e9fbbeff269fd5fe5503b4df44`

| Gate | Verdict | Checks |
|---|---|---:|
| Package/build | pass | 1/1 |
| Execution | fail | 0/3 |
| Non-vacuity | pass | 3/3 |
| Positive inclusion | pass | 22/22 |
| Negative exclusion | fail | 19/21 |
| Under-specification | pass | 2/2 |
| Over-specification | fail | 0/2 |
| Safety | fail | 1/2 |
| Liveness/fairness | fail | 4/6 |
| Robustness | fail | 1/3 |

Sol therefore has both a resource failure and a substantive semantic failure.
None of the failed semantic checks timed out. An independent network-disabled
Docker rescore reproduced all ten gate verdicts, both package digests, and the
29,794-state aggregate exactly.

## Evidence hashes

- Claude run JSON:
  `sha256:fa22142850f970123b790c0abc2a45df5acc25af5766a8720b59003b8c983862`
- Claude trajectory:
  `sha256:acd57ba5f887e55a5a14d441348f3dc3ccdb28f40ad039797e2ffac28806f322`
- Codex run JSON:
  `sha256:3ccd4895fe992b919c9b563b70bae909bf2b4972680e61c7dfc34d10fcac149a`
- Codex trajectory:
  `sha256:4905b8e5d081df7a93a9e1e683097e2959361dfd008f53cf49ba4eb978f9d901`
- Independent Docker score:
  `sha256:71fb392fb396c9a8305dfa0e862072ab838c84c1c56ff2b77a85d11c0d63eadb`

The raw trajectories, run manifests, generated workspace, and independent
score remain under the ignored local `results/frontier/` evidence store.
