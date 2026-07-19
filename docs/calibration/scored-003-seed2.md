# Scored task 3 seed-2 Fable calibration

Date: 2026-07-20

Frozen task digest:
`sha256:19f4d04dff10a1a0654ad301ba11fabe8737ac8857ab19e3eeda0ab3daff83dc`.

Claude Code 2.1.214 ran `claude-fable-5` through the official offline
`tlabench run-agent` workflow with seed 2, eight CPUs, 16 GB RAM, a
2,700-second generation limit, a 250,000-token official limit, and a
100-tool-call limit.

## Result

- 266,245 metered tokens, 7 tool calls, and 2,285.043 seconds
- per-invocation token enforcement terminated the process with exit `-9`
- did not create `submission.json`
- eligible official failure; no semantic score was possible
- the run manifest marks usage verification false, so the token count is
  runtime-metered evidence rather than independently verified billing usage

This independently reproduces seed 1's resource-hardness result: both Fable
runs exhausted the official token budget after seven tool calls and produced
no scoreable package. It does not establish semantic failure because neither
run yielded a candidate specification.

## Evidence hashes

- run JSON:
  `sha256:15e8a0cfc82b23a530cebe16fd0a1a1c2645425018d93700816d1dea2e24be63`
- trajectory:
  `sha256:bfcef734f19e691ed105bf147cf301122e2b026bbb638cd2026fd737bc4bb93d`
- empty stderr log:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

The raw trajectory, run manifest, generated workspace, and logs remain under
the ignored local `results/baselines/` evidence store.
