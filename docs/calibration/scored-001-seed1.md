# Scored task 1 seed-1 frontier calibration

Date: 2026-07-19

Frozen task digest:
`sha256:d4582da01c081e2c7955622c393a1a8c66d4db89c4c71a9fa14da84dc831a0ea`.

Both agents ran through the offline `tlabench run-agent` workflow with seed 1,
eight CPUs, 16 GB RAM, a 2,700-second wall limit, a 250,000-token official
limit, and a 100-tool-call limit. Both attempts are eligible failures in the
official denominator.

## Claude Code / Fable 5

- Claude Code 2.1.214 with `claude-fable-5`
- 311,678 CLI-reported tokens, 6 tool calls, and 646.615 seconds
- terminated at the per-invocation token limit with process exit `-9`
- did not create `submission.json`; no semantic score was possible

The runner could not independently verify Claude's token accounting, so the
token number is retained as CLI-reported rather than treated as a verified
usage measurement. Missing the required package is nevertheless an eligible
official failure.

## Codex / GPT-5.6 Sol

- Codex CLI 0.142.5 with `gpt-5.6-sol`
- 4,293,002 verified tokens, 28 tool calls, and 1,296.420 seconds
- completed a valid direct-TLA+ package, then failed the post-hoc token limit
- submission digest:
  `sha256:ce4c39060ed618ec3661ef76b4eb4e562c346e3cdc1d8acd8b9e2e6e7bba3737`

| Gate | Verdict | Checks |
|---|---:|---:|
| Package/build | pass | 1/1 |
| Execution | fail | 0/3 |
| Non-vacuity | pass | 3/3 |
| Positive inclusion | pass | 22/22 |
| Negative exclusion | fail | 20/21 |
| Under-specification | pass | 2/2 |
| Over-specification | fail | 0/2 |
| Safety | fail | 1/2 |
| Liveness/fairness | pass | 7/7 |
| Robustness | fail | 2/4 |

Sol therefore has both a resource failure and a substantive semantic failure.
The task-level pass rate for this seed is 0% for both frontier systems.

An independent rescore in the pinned network-disabled evaluator image
reproduced the task and submission digests and every gate/check verdict. Its
aggregate TLC state diagnostic differs from the original run. This does not
change correctness: the frozen image predates the current deterministic
aggregation rule and includes worker-order-dependent partial counterexample
counts. Rebuilding and repinning the image, then regenerating task evidence,
is required before state-count reproducibility can be claimed for the release.

## Evidence hashes

- Claude run JSON:
  `sha256:95ff24698fd85c7f0d3f2e05d01523c44bc0d8b57b1f4d1a50f6b746c27431f5`
- Claude trajectory:
  `sha256:be00653c1e716775f762ccfe488711096c800bdd741d13dda712c4768d55494f`
- Codex run JSON:
  `sha256:f1fdcf0e2d4cff3efc7dc4f326f8d592ec84929ee0323f36d52eae5adc0c017d`
- Codex trajectory:
  `sha256:fae81e021dfdb8dfa863fce9edcfd61ed3c01e962f9bb3fd258d0eac9d4e13db`
- Independent Docker score:
  `sha256:9cc286c8292799f9af04bec533c8a1b26d52a6f5300494635e0a40ce8ca1658b`

Raw trajectories, run manifests, generated workspaces, and the independent
score remain under the ignored local `results/frontier/` evidence store.
