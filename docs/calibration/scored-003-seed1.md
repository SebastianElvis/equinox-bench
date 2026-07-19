# Scored task 3 seed-1 frontier calibration

Date: 2026-07-20

Frozen task digest:
`sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.

The agents use the official offline `tlabench run-agent` workflow with seed 1,
eight CPUs, 16 GB RAM, a 2,700-second generation limit, a 250,000-token
official limit, and a 100-tool-call limit. Post-generation scoring uses the
networkless evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers.

## Claude Code / Fable 5

- Claude Code 2.1.214 with `claude-fable-5`
- 254,777 reported tokens, 7 tool calls, and 2,394.622 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json` or any other submission file
- eligible official failure; no semantic score was possible

This is evidence of resource hardness only. Because there is no candidate
package to score, it is not evidence that Fable's attempted model was
semantically wrong.

## Codex / GPT-5.6 Sol

Pending on the same frozen task digest and seed.

## Evidence hashes

- Claude run JSON:
  `sha256:efd0e3ab6784df36d6b734bb69f8c65ced2299d8b1a2f999158f7c85a00d1884`
- Claude trajectory:
  `sha256:82fdd4026a98c496651413098e945e2f4233c01bf641891fb03a10abad9ef8f4`

The raw trajectory, run manifest, stderr log, and anonymous workspace remain
under the ignored local `results/baselines/` evidence store.
