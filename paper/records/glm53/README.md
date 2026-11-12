# OpenCode + GLM-5.3 pass@3 result

This directory stores the public records for the separate OpenCode + GLM-5.3 campaign.
The paper combines this campaign with the four Codex and Claude Code agents.

The run used OpenCode with `zai-coding-plan/glm-5.3` and high effort.
The first campaign used OpenCode 1.18.15, and the new attempts used 1.18.20.
It used 115 tasks and seeds 1, 2, and 3.
All 345 generation attempts have a terminal eligible record.

The archived accounting fields record 105 official passes.
The paper derives success only from the five public checks.
It therefore records 110 equivalence passes in 345 eligible attempts, or 31.88%.
The paper pass@3 result is 47 of 115 complete task groups, or 40.87%.
Its 95% Wilson interval is 32.3%--50.0%.
No task group is incomplete.
No run has an evaluator infrastructure error.

PR 59 changed the prompts for 68 tasks.
The observable-encoding check then revised the prompts of 56 tasks.
The campaign generated new candidates for every revised task and reused the
candidates of the other tasks.
The campaign scored all 345 candidates again with one evaluator image.

The scorer used this immutable evaluator image:

`tla-agent-bench:encoding-fix4@sha256:66bb4510cee8f14e5e330f174aa559b720481d3b358d9e4d7c9e1e7c1f7b1c07`

The image uses source revision `d7a11de8b010b9e62a01eba8dd326ffe7d5d2f1f`.
Its evaluator code digest is
`72c4a6d185c2f642a73b338beb1abd06a788fbc0d5ef233c95c76bf8df3f28a1`.

The files have these SHA-256 digests:

- `evaluation-runs.json`:
  `1ac9a1d7583287173caae333ca6ade3597251ae67ff0db9f2adabf8ff79770a6`
- `checkpoint.json`:
  `60557b334949e369330a45192ab94db489c82310a6a028bb525951da134da5dd`
- `eval-task-set.json`:
  `ad3a642c1b46d17a38b712226d623c626074871ae46e4c8d10bf91b8b1d7b37e`

The Equinox raw evidence repository records the first-campaign state at commit
`1429ff8a3f8f356fd3eab417b0624b23a684dd8b`.
It does not yet hold the local result root of the new attempts.

Run this command to reproduce the archived accounting summary:

```sh
uv run tlabench summarize paper/records/glm53/evaluation-runs.json --k 3
```
