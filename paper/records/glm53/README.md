# OpenCode + GLM-5.3 pass@3 result

This directory stores the public records for the separate OpenCode + GLM-5.3 campaign.
The paper combines this campaign with the four Codex and Claude Code agents.

The run used OpenCode with `zai-coding-plan/glm-5.3` and high effort.
The first campaign used OpenCode 1.18.15, and the new attempts used 1.18.20.
It used 115 tasks and seeds 1, 2, and 3.
All 345 generation attempts have a terminal eligible record.

The archived accounting fields record 109 official passes.
The paper derives success only from the five public checks.
It therefore records 114 equivalence passes in 345 eligible attempts, or 33.04%.
The paper pass@3 result is 49 of 115 complete task groups, or 42.61%.
Its 95% Wilson interval is 34.0%--51.7%.
No task group is incomplete.
No run has an evaluator infrastructure error.

PR 59 changed the prompts for 68 tasks.
The observable-encoding check and a value-shape review then revised the prompts of 62 tasks.
The campaign generated new candidates for every revised task and reused the
candidates of the other tasks.
The campaign scored all 345 candidates again with one evaluator image.

The scorer used two immutable evaluator images with the scored profile:

- `tla-agent-bench:encoding-fix5@sha256:877d826f801301e0132cf531a53aef4361bd592fc1fddee609410e1f88b4401e`,
  source revision `727ba2d846d488302ce63716e698239e051dabe3`, for 29 attempts.
- `tla-agent-bench:encoding-fix4@sha256:66bb4510cee8f14e5e330f174aa559b720481d3b358d9e4d7c9e1e7c1f7b1c07`,
  source revision `d7a11de8b010b9e62a01eba8dd326ffe7d5d2f1f`, for 316 attempts.

The files have these SHA-256 digests:

- `evaluation-runs.json`:
  `20b6d952ad7d937741f34e67058973686abd819fc48961f490de33f14f23474f`
- `checkpoint.json`:
  `329a3b3ce9b06b7c4479ab322457f0b2637cd2a8c00c3276d1d4521543057621`
- `eval-task-set.json`:
  `ad3a642c1b46d17a38b712226d623c626074871ae46e4c8d10bf91b8b1d7b37e`

The Equinox raw evidence repository records the first-campaign state at commit
`1429ff8a3f8f356fd3eab417b0624b23a684dd8b`.
It does not yet hold the local result root of the new attempts.

Run this command to reproduce the archived accounting summary:

```sh
uv run tlabench summarize paper/records/glm53/evaluation-runs.json --k 3
```
