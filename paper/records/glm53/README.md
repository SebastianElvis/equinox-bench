# GLM-5.3 + OpenCode pass@3 result

This directory stores the public records for the separate GLM-5.3 + OpenCode campaign.
The paper combines this campaign with the four Codex and Claude Code configurations.

The run used OpenCode 1.18.15 with `zai-coding-plan/glm-5.3` and high effort.
It used 115 tasks and seeds 1, 2, and 3.
All 345 generation attempts have a terminal eligible record.

The archived accounting fields record 60 official passes.
The paper derives success only from the five public checks.
It therefore records 63 equivalence passes in 345 eligible attempts, or 18.26%.
The paper pass@3 result is 27 of 115 complete task groups, or 23.48%.
Its 95% Wilson interval is 16.7%--32.0%.
No task group is incomplete.
No run has an evaluator infrastructure error.

PR 59 changed the prompts for 68 tasks.
The campaign generated 204 new candidates for these tasks.
It reused 141 candidates for the unchanged tasks.
The campaign scored all 345 candidates again with one evaluator image.

The scorer used this immutable evaluator image:

`tla-agent-bench:glm53-prompt-audit@sha256:e7afff57322ef69e3d8d6dbc690f6683d4bb1fe70feb3357686fa1a323617df6`

The image uses source revision `12e5fafdcf9cf21dde772bb0a8bca104bc2c4788`.
Its evaluator code digest is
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

Run this command to reproduce the archived accounting summary:

```sh
uv run tlabench summarize paper/records/glm53/evaluation-runs.json --k 3
```
