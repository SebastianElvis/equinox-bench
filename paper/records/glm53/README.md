# GLM-5.3 pass@3 result

This directory stores the public records for the separate GLM-5.3 campaign.
The paper does not include this campaign in the four-configuration result.

The run used OpenCode 1.18.15 with `zai-coding-plan/glm-5.3` and high effort.
It used 115 tasks and seeds 1, 2, and 3. All 345 generation attempts have a
terminal eligible record.

The final result has 50 official passes in 342 eligible attempts. The official
run rate is 14.6%. The pass@3 result is 22 of 112 complete task groups, or
19.6%. The task-cluster 95% interval is 12.5%--27.7%. Three task groups are
incomplete because their evaluator retries reached the fixed behavior limit.

The refreshed retries produced these results:

- `yoyo-election-all-graphs`, seed 1, reached the 5,400-second limit. It did
  not produce a valid declared submission.
- `yoyo-election-with-pruning`, seed 3, completed with a valid submission. It
  failed the official evaluator.

These attempts kept an evaluator infrastructure error after three new scoring
attempts:

- `ccf-abstract-consensus`, seed 1.
- `chang-roberts-apalache-instance`, seed 2.
- `kame-separate-counts-orphan-chain`, seed 2.

The scorer used this immutable evaluator image:

`tla-agent-bench:local@sha256:61ff8de2d0dd9e663f03020179d749e84e24fa4101b692810185526eb0e11659`

The files have these SHA-256 digests:

- `evaluation-runs.json`:
  `1f8439fe796af0032627805b65711a3788869ee06b05c35b0235a8db6816b574`
- `checkpoint.json`:
  `ddc9f13419169752fddab8e30b1432783a2654f5fdbc9aecf019bdaaae9cf051`
- `eval-task-set.json`:
  `ad3a642c1b46d17a38b712226d623c626074871ae46e4c8d10bf91b8b1d7b37e`

The Equinox raw evidence repository records the final state at commit
`976e0e92e`.

Run this command to reproduce the public summary:

```sh
uv run tlabench summarize paper/records/glm53/evaluation-runs.json
```
