# GLM-5.3 pass@3 result

This directory stores the public records for the separate GLM-5.3 campaign.
The paper does not include this campaign in the four-configuration result.

The run used OpenCode 1.18.15 with `zai-coding-plan/glm-5.3` and high effort.
It used 115 tasks and seeds 1, 2, and 3. All 345 generation attempts have a
terminal eligible record.

The final result has 60 official passes in 345 eligible attempts. The official
run rate is 17.39%. The pass@3 result is 26 of 115 complete task groups, or
22.61%. The task-cluster 95% interval is 14.78%--30.43%. No task group is
incomplete. No run has an evaluator infrastructure error.

PR 59 changed the prompts for 68 tasks. The campaign generated 204 new
candidates for these tasks. It reused 141 candidates for the unchanged tasks.
The campaign scored all 345 candidates again with one evaluator image.

The scorer used this immutable evaluator image:

`tla-agent-bench:glm53-prompt-audit@sha256:e7afff57322ef69e3d8d6dbc690f6683d4bb1fe70feb3357686fa1a323617df6`

The image uses source revision
`12e5fafdcf9cf21dde772bb0a8bca104bc2c4788`. Its evaluator code digest is
`b483cd9bc92bfb3c33aa290a7e0e3804a6df064dc5a1b04d3c2b4c59d7d01706`.

The files have these SHA-256 digests:

- `evaluation-runs.json`:
  `9d9c4e9d94af6a06aac0b6439ddc33098ffae4ce6e27dc8dbb554c2f9848f5bf`
- `checkpoint.json`:
  `9fbe1fac6a512c7aacea327fb68d8a8d355e57fd553b186279a5b1562785f766`
- `eval-task-set.json`:
  `ad3a642c1b46d17a38b712226d623c626074871ae46e4c8d10bf91b8b1d7b37e`

The Equinox raw evidence repository records the final state at commit
`1429ff8a3f8f356fd3eab417b0624b23a684dd8b`.

Run this command to reproduce the public summary:

```sh
uv run tlabench summarize paper/records/glm53/evaluation-runs.json --k 3
```
