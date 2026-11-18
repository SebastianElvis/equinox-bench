# OpenCode + GLM-5.3 pass@3 result

This directory stores the public records for the separate OpenCode + GLM-5.3 campaign.
The paper combines this campaign with the four Codex and Claude Code agents.

The run used OpenCode with `zai-coding-plan/glm-5.3` and high effort.
The first campaign used OpenCode 1.18.15, and the new attempts used 1.18.20.
It used 115 tasks and seeds 1, 2, and 3.
All 345 generation attempts have a terminal eligible record.
The retry record preserves three attempts that end with `agent_error`.
The final matrix includes their eligible replacements.

The archived accounting fields record 166 official passes.
The paper derives success only from the five public checks.
It therefore records 178 equivalence passes in 345 eligible attempts, or 51.59%.
The paper pass@3 result is 77 of 115 planned task groups, or 66.96%.
Its 95% Wilson interval is 57.9%--74.9%.
No task group is incomplete.
No run has an evaluator infrastructure error.

PR 59 changed the prompts for 68 tasks.
Checks of observable encodings, value shapes, transitions, and source names then revised the prompts of 78 tasks.
The campaign generated new candidates for every revised task and reused the
candidates of the other tasks.
The campaign scored all 345 candidates again with the evaluator images below.

The scorer used two immutable evaluator images with the scored profile:

- `tla-agent-bench:encoding-fix5@sha256:877d826f801301e0132cf531a53aef4361bd592fc1fddee609410e1f88b4401e`,
  source revision `727ba2d846d488302ce63716e698239e051dabe3`, for 174 attempts.
- `tla-agent-bench:encoding-fix4@sha256:66bb4510cee8f14e5e330f174aa559b720481d3b358d9e4d7c9e1e7c1f7b1c07`,
  source revision `d7a11de8b010b9e62a01eba8dd326ffe7d5d2f1f`, for 171 attempts.

The files have these SHA-256 digests:

- `evaluation-runs.json`:
  `83be3ad1bcee16318ebc3138760ba2c0baef4297d741cc7914db9d5052532a19`
- `checkpoint.json`:
  `bcd0ebc8e10030204572856c0a7f90bef32e9298ed9ba0f1941073f21ff79e43`
- `eval-task-set.json`:
  `ad3a642c1b46d17a38b712226d623c626074871ae46e4c8d10bf91b8b1d7b37e`

- `generation-retries.json`:
  `65358f82cfbbd4b076b82217ad531e3ae5d65b0ae8c3e8fe5372b2370235b162`

The raw result root remains private.

Run this command to reproduce the archived accounting summary:

```sh
uv run tlabench summarize paper/records/glm53/evaluation-runs.json --k 3
```
