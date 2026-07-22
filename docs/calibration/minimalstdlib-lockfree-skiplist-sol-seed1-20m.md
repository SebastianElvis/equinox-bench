# Skip-list reclamation: Codex seed 1 with generous resources

## Status

This is an early construction diagnostic. It is not an official benchmark
score. The task itself is not calibration-eligible because one required source
action is absent from every pinned upstream configuration and full robustness
does not pass.

## Agent run

- Task: `minimalstdlib-lockfree-skiplist-reclamation`
- Agent: Codex CLI 0.144.6
- Model: `gpt-5.6-sol`
- Seed: 1
- Limits: 90 minutes, 20,000,000 tokens, 300 tool calls, 8 CPUs, 16 GiB
- Actual use: 1,050.051 seconds, 3,726,960 measured tokens, 29 tool calls
- Termination: normal completion
- Package/build diagnostic: pass
- Candidate TLC diagnostic: 39,305 generated states and 12,653 distinct states

The candidate added two legal auxiliary variables, `cpuMap` and
`removeTargetGone`. The old shared-state wrapper could not bind them and first
reported an evaluator infrastructure error. That result was discarded. The
general evaluator was fixed before the candidate was scored.

## Bounded semantic result

The clean pinned image
`sha256:418dccb20b60710e83b21f637773eb83bfc55a636c292471886f701f704e9f66`
exhausted the full oracle and candidate graphs separately. It then checked
weak observable trace inclusion in both directions while preserving possible
auxiliary-state histories.

| Direction | Verdict | Source states / edges | Target states / edges |
|---|---|---:|---:|
| Oracle behavior in candidate | semantic mismatch | 12,487 / 27,608 | 5,115 / 9,114 |
| Candidate behavior in oracle | semantic mismatch | 5,115 / 9,114 | 12,487 / 27,608 |

Both directions fail at observable depth zero: the initial observable states
do not match. Source inspection confirms concrete differences. For example,
the candidate uses `"Idle"` and `"None"` where the oracle uses `"idle"` and
`"none"`, and it initializes operation keys with an added `NoKey` value rather
than an element of `Keys`.

This is a completed-agent semantic failure. It is not a timeout, token-limit,
tool-limit, package, or evaluator failure. It still contributes no official
pass rate because the task has not passed every calibration gate.

## Frozen evidence

- `registry/frontier-raw-minimalstdlib-lockfree-skiplist-reclamation-codex-seed1-v1.json`
- `registry/frontier-diagnostic-minimalstdlib-lockfree-skiplist-reclamation-codex-seed1-v1.json`
- `registry/frontier-semantic-minimalstdlib-lockfree-skiplist-reclamation-codex-seed1-v1.json`

The frozen semantic record has SHA-256
`86bcf037f0b394899b1f017790e62f579d4febb3144d1e57004b38f11a64e7d3`.
