# Azure buffer-pool singleflight recovery: Fable 5 seed 1

## Status

This is a post-resource-attestation breadth-calibration datapoint for the
upstream-derived `azure-bufferpool-singleflight-recovery` task. It is not an
official task verdict and does not contribute to a 150-task score.

Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 647.019 seconds,
made five tool calls, and accumulated 251,341 runtime-metered tokens. The
supervisor killed the process between invocations after the 250,000-token
limit was exceeded. The run produced no `Solution.tla`, so package validation
failed and the semantic sidecar could not run.

| Field | Result |
|---|---|
| Termination | `token_limit` |
| Agent completed | false |
| Budget compliant | false |
| Candidate package | invalid; `Solution.tla` missing |
| Semantic equivalence | not assessed |
| Diagnostic `official_pass` | null |

Docker capacity was sufficient: 10 effective CPUs and 17,250,099,200 bytes
were available for the requested 8 CPUs and 16 GiB. Under the planned
mandatory resource and package gates, this seed is a failure. Because the
current breadth runner is diagnostic and no candidate reached semantic
evaluation, `official_pass` and `semantic_score` remain null.

## Reproducibility

The local raw artifacts are intentionally excluded from Git. Their recorded
SHA-256 hashes are:

- `run.json`: `5cf676af5698e0e80296e43056ae3067284eeebff170d384b4f57ab003628c1c`
- `trajectory.jsonl`: `2bb054512fbb9c6275d57fc841c0b449229443da5c2f08e191d222d1122fa78f`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- batch record: `0e9e17ba5113a4ab72cf69eb00713cde752ddec86d341f8247f5a59634a2dd26`

This is an early selected-task datapoint, not evidence that the complete
benchmark is below 40%. It does show that another source-backed recovery task
is not trivially solved within the declared Fable budget.
